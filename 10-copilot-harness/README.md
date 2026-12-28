# Meeting Prep Agent with the Microsoft Copilot Harness: Setup Guide

Most agents answer with a wall of text. With the Microsoft Copilot harness, a prompt agent in Microsoft Foundry can run a loop of steps, use tools, write files, and hand you a finished document. This guide repeats the build from [my video](https://www.youtube.com/watch?v=wHdV3kq9om4): a meeting prep agent that takes a company name, researches it on the web, follows a reusable skill, and returns a Word brief.

> **Public preview.** The Copilot harness has no service-level agreement yet. Use it to learn and test, not for production.

**What is an agent harness?** Think of a car. The AI model is the engine. The harness is the rest of the car: the tools are the wheels, the loop is the gearbox, the permissions are the brakes, and the trace is the dashboard. You're still the driver.

**You need:**

- An Azure subscription, and permission to create a Foundry project
- The **Foundry User** role on the project for your own account
- Permission to assign roles on the project, or someone who can do it for you (step 6)

## Step 1: Create the project and deploy a model

1. In [Microsoft Foundry](https://ai.azure.com), create a project.
2. Open **Advanced options** and check the **region**. Mine defaulted to West US 3. I used **Southeast Asia**. Check the [supported regions](https://learn.microsoft.com/azure/foundry/agents/concepts/limits-quotas-regions#microsoft-copilot-harness-preview) for your own choice.
3. Deploy a model that supports **reasoning and tool calling**. I used `gpt-5.4-mini` (Global Standard, 150K tokens per minute). Bring your own model isn't supported with the harness yet.

## Step 2: Create the agent with the harness

1. **Agents** > **New agent** > **Build an agent**. Name it `meeting-prep`.
2. Keep the interaction mode on **Text**.
3. Tick **Use the Microsoft Copilot harness**, then create the agent.

You can only choose the harness when you create the agent. During the preview, you can't switch an existing agent to it.

## Step 3: Choose the harness tools

In the agent's **Tools** section, open **Harness tools**. All five are on by default, so switch off what you don't need.

| Tool | What it does | My setting |
|---|---|---|
| File system read | Reads files in the workspace | On |
| File system write | Creates and changes files in the workspace | On |
| Web | Fetches a page from a URL | On |
| Shell | Runs commands | On |
| Subagents | Hands work to other agents | Off |

**Be careful with Shell.** It can read files, write files and reach the network. If Shell stays on, turning off the file or web tools isn't a real security boundary.

## Step 4: Add web search and the skill

1. In **Tools**, select **Add** and turn on **Web search**. It finds pages. The harness **Web** tool is different: it opens an address the agent already has. Web search is billed separately.
2. Select **Add** > **Add skills**, and create a skill named `meeting-brief`.
3. Use the description and the numbered rules from [`meeting-brief/SKILL.md`](meeting-brief/SKILL.md). This is the final version, after three rounds of fixes. Rule 4 says who "we" are, so change it to match your business.

## Step 5: Add the instructions

```
You prepare people for customer meetings. Use the meeting-brief skill for every request.
Use web search for current information and cite the sources you consulted.
When the brief is finished, always upload the file to the Foundry project and return it.
Never invent a fact. If you can't confirm something, say so.
```

Keep the upload sentence. Without it, my agent built the file but never handed it over.

Select **Save and start new chat**.

## Step 6: Let the agent return files

The agent has its own identity, and that identity uploads the finished file. Without the right role, the run ends with **Foundry Files access denied**.

1. Open the agent's **Details** tab > **Identity and access**, and copy the agent identity's **ID**.
2. In the Azure portal, open the **Foundry project** > **Access control (IAM)** > **Add role assignment**.
3. Choose **Foundry User**.
4. Under **Members**, paste the ID to find the agent. Searching by its short name found nothing for me.
5. Assign the role, wait up to five minutes, then start a **new chat**.

Assign it to the agent's identity, not to your own account or the project's managed identity.

If you prefer the command line (Cloud Shell or Azure CLI):

```bash
PROJECT_ENDPOINT="https://<account>.services.ai.azure.com/api/projects/<project>"
PROJECT_ID="/subscriptions/<subscription-id>/resourceGroups/<resource-group>/providers/Microsoft.CognitiveServices/accounts/<account>/projects/<project>"
AGENT_NAME="meeting-prep"

AGENT_IDENTITY_ID=$(az rest --method GET \
  --url "$PROJECT_ENDPOINT/agents/$AGENT_NAME?api-version=v1" \
  --resource "https://ai.azure.com" \
  --query "instance_identity.principal_id" \
  --output tsv)

# 53ca6127-... is the built-in Foundry User role
az role assignment create \
  --assignee-object-id "$AGENT_IDENTITY_ID" \
  --assignee-principal-type ServicePrincipal \
  --role "53ca6127-db72-4b80-b1b0-d745d6d5456d" \
  --scope "$PROJECT_ID"
```

## Step 7: Run it

```
Prepare me for a first meeting with Maersk. Build the brief as a Word document.
```

My final run took about two minutes and returned a two-page brief with a company snapshot, recent news, likely priorities, questions to ask, and dated sources.

To download the file, find it under **Data** in Foundry by its file ID. My downloads arrived named with the file ID and no extension, so add `.docx` before you open them.

## Step 8: Check the work, then fix the skill

Check every fact before you use a brief. My first versions looked good and still had problems:

| Skill version | What went wrong | The rule that fixed it |
|---|---|---|
| 1 | Wrote the questions as if the customer was our supplier | "We are a cloud and AI services provider. The named company is our customer." |
| 2 | Used the wrong year's results, and news over a year old | "Recent news means the last 90 days only" and "Use the latest full-year results published" |
| 3 (final) | Both problems fixed. Still check every brief yourself | |

**Saving a new skill version doesn't update your agent.** The agent stays pinned to the version it was saved with, even though the skill panel shows the new text. To update it, remove the skill, add it back, and save the agent. Then check the skill's version in the agent's **YAML** tab.

## Step 9: Read the trace

Open the agent's **Traces** to see every step with its input and output. My final run made 29 tool calls. Six web page requests timed out in two waves of 30 seconds, which was almost half the run, and the final answer never mentioned it.

## What it costs

You pay for model tokens, web search, and sandbox time while the agent runs. My final brief used about 301,000 tokens, almost all of them input, because each step sends the context back to the model. Check current prices before you run it at scale.

## Where to use it

- Meeting prep, as in this guide
- Turning a spreadsheet into a short report with charts
- Drafting a document from a template and a set of source files

Not sure which agent to build? Use a **default prompt agent** when instructions and a few tools are enough, the **Copilot harness** when the job needs files, commands, skills and several steps, and a **hosted agent** when you want your own framework and control of the loop.

## Gotchas

- **Region default:** check it under Advanced options before you create the project.
- **Harness is set at creation:** you can't add it to an existing agent.
- **Foundry User for the agent identity:** needed on the project, or the file upload fails.
- **Ask for the upload:** tell the agent to upload and return the file.
- **Skill versions are pinned:** re-add the skill after you change it.
- **The workspace isn't storage:** save important files to Foundry Files or another durable service.
- **Foundry Memory and bring your own model:** not supported with the harness yet.
- **Network access:** you can add network rules to a guardrail to control which sites the sandbox reaches directly.

## Sources

- [Use the Microsoft Copilot harness with prompt agents](https://learn.microsoft.com/azure/foundry/agents/how-to/use-tools-skills-copilot-harness)
- [Quickstart: Create a web research agent](https://learn.microsoft.com/azure/foundry/agents/quickstarts/create-web-research-agent)
- [Use skills in Foundry](https://learn.microsoft.com/azure/foundry/agents/how-to/tools/skills)
- [Limits, quotas and regions](https://learn.microsoft.com/azure/foundry/agents/concepts/limits-quotas-regions)
- [Microsoft Copilot harness in Foundry (blog)](https://devblogs.microsoft.com/foundry/microsoft-copilot-harness-in-foundry/)
