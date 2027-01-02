# MCP Tools and Foundry Toolbox: Setup Guide

Give an AI agent a long list of MCP tools and two things can go wrong: it spends tokens reading the list, and it picks the wrong tool. In my video (coming soon to [my YouTube channel](https://www.youtube.com/channel/UCsnUrN79kk2QDEjJR_ZaZhg)), I asked one agent the same questions with four different tool setups in Microsoft Foundry. This guide repeats the build, the test and the results.

> **Check the status before production.** In Microsoft's September 2026 update, tool search and toolboxes for hosted agents were generally available. Toolboxes for prompt agents, which this guide uses, were in public preview. The Foundry MCP Server is also in preview.

**The short version**

- A toolbox gives you sharing, versions and control. On its own, it doesn't save tokens.
- Tool search helps when the list is really long. With 33 tools, it only helped me sometimes.
- A small toolbox with only the tools the job needs was the cheapest and most predictable setup.
- Test your approval prompts again after you turn on tool search.

**You need:**

- An Azure subscription and a [Microsoft Foundry](https://ai.azure.com) project with a deployed model. I used `gpt-5.4-mini`.
- The **Foundry User** role on the project
- An MCP server to test with. I used the Foundry MCP Server (preview).

## Step 1: Create the agent and give it context

1. Create a prompt agent. Mine is called `foundry-helper`. Set reasoning effort to **low** if you want to match my numbers.
2. Add instructions:

```
You help our team check this Microsoft Foundry project. Use your tools to answer from live data.
Look for a suitable tool before saying you can't help. Keep answers short.
Project endpoint: https://<account>.services.ai.azure.com/api/projects/<project>
Foundry resource ID: /subscriptions/<subscription-id>/resourceGroups/<resource-group>/providers/Microsoft.CognitiveServices/accounts/<account>
```

Keep the resource ID line. Without it, my agent couldn't use the right tool for the model retirement question. It called `model_details_get` instead, and that one step used 44,179 tokens.

## Step 2: Setup 1, connect the tools directly

1. In the agent's **Tools** section, add the Foundry MCP Server.
2. Enter the names of the tools you want to allow, separated by commas. The server has 79 tools, and some of them create and delete things. I allowed these 33, all read only:

```
agent_container_status_get, agent_definition_schema_get, agent_get, continuous_eval_get, data_generation_job_get, evaluation_comparison_get, evaluation_dataset_get, evaluation_dataset_versions_get, evaluation_get, evaluation_suite_generation_job_get, evaluation_suite_get, evaluator_catalog_get, evaluator_generation_job_get, model_benchmark_get, model_benchmark_subset_get, model_catalog_list, model_deployment_get, model_deprecation_info_get, model_details_get, model_monitoring_metrics_get, model_quota_list, model_similar_models_get, model_switch_recommendations_get, project_connection_get, project_connection_list_metadata, project_connection_list, session_file_list, session_file_stat, session_get, session_list, session_logstream, toolbox_get, toolbox_version_get
```

## Step 3: Setup 2, build a toolbox

1. Open **Tools** > **Toolboxes** > **Create toolbox**.
2. Enter a name and a clear description.
3. Under **Included**, remove the defaults you don't need. Mine started with web search and code interpreter.
4. Add your MCP server, open its settings, and enter the same allowed tools.
5. Turn **Tool search** off, then create the toolbox.
6. In the agent, attach the toolbox. It replaces the tools you connected directly.

## Step 4: Setup 3, turn on tool search

1. Open the toolbox, turn on **Tool search** and save. This creates a new version.
2. Point the agent to the new version (step 6).

The model now sees two tools instead of 33: `tool_search` finds a tool and `call_tool` runs it. A search returns up to 5 matches by default and 10 at most, and the model chooses the number. In my test it asked for 10 on the first question every time, which cancelled out the saving.

## Step 5: Setup 4, make a small toolbox

Change the allowed list to only what the job needs. These five covered both of my questions:

```
agent_get, model_deployment_get, model_deprecation_info_get, project_connection_list, toolbox_get
```

My first try also had `model_catalog_list`. It was cheap, but the agent used that tool and told me no retirement date was shown. Check the answer, not just the token count.

## Step 6: Move the agent to the new version

Saving a toolbox creates a new version, but two things stay behind:

- **The default version** stays the same until you open the version list and select **Set as default**.
- **Your agent** stays pinned to the version you attached in the portal. Open the toolbox menu on the agent, choose **Switch version**, then save the agent.

You can see the pin in the agent's **YAML** tab. From code, you choose which one you want:

| Endpoint | What it serves |
|---|---|
| `{project_endpoint}/toolboxes/{toolbox_name}/versions/{version}/mcp?api-version=v1` | That exact version |
| `{project_endpoint}/toolboxes/{toolbox_name}/mcp?api-version=v1` | The default version |

## Step 7: Measure it with your own questions

Use the same instructions for every setup, start a new chat for each run, and keep approvals the same. Each approval makes the model read the context again, so a setup that asks for approval looks more expensive.

My results, in tokens, with approvals off and three runs of each question:

| Setup | "List the agents in this project and the model each one uses." | "When does gpt-5.4-mini retire?" |
|---|---|---|
| 1. Direct, 33 tools | 5,888 / 5,884 / 5,880 | 4,757 / 4,722 / 4,774 |
| 2. Toolbox, 33 tools | 5,904 / 5,907 / 5,893 | 4,846 / 44,594 / 44,604 |
| 3. Toolbox with tool search, 33 tools | 6,242 / 6,295 / 6,306 | 3,185 / 12,574 / 43,021 |
| 4. Small toolbox, 5 tools | 2,591 / 2,589 / 2,580 | 1,519 / 1,514 / 2,434 |

Every answer was correct. This is one model, two questions and three runs, so use it as a guide, not a benchmark. Microsoft's own test, with more than 600 tools on average, went from over 313,000 input tokens per call to 18,000 with tool search.

To see where your tokens go, open the agent's **Traces** tab and check which tool was called and how much it sent back.

## Which setup should you use?

| Your situation | Start with |
|---|---|
| A few tools, one agent | Direct tools |
| Several agents share the same tools | A toolbox |
| Hundreds of tools, and different questions need different ones | A toolbox with tool search |
| Any of these | Remove the tools you don't need |

## Gotchas

- **Approvals can go quiet with tool search.** I set the tools to ask before every call. With tool search off, Foundry asked. With tool search on, three runs answered without asking. Microsoft's docs say the toolbox endpoint doesn't block a call that needs approval. The agent runtime has to enforce it.
- **The allowed list is the safer control.** A tool that isn't on the list can't be used.
- **Approvals cost tokens.** With the small toolbox, the first question went from about 2,600 to about 3,400 tokens. That's worth paying when a tool changes data.
- **Same question, different bill.** The model can pick a different tool on each run. Run each test more than once.

## Sources

- [Create and manage a toolbox in Foundry](https://learn.microsoft.com/azure/foundry/agents/how-to/tools/toolbox)
- [Enable tool search in a toolbox](https://learn.microsoft.com/azure/foundry/agents/how-to/tools/tool-search)
- [Enforce tool approval](https://learn.microsoft.com/azure/foundry/agents/how-to/tools/use-toolbox-hosted-agent#enforce-tool-approval)
- [Foundry MCP Server: available tools](https://learn.microsoft.com/azure/foundry/mcp/available-tools)
- [What's new in Microsoft Foundry, September 2026](https://devblogs.microsoft.com/foundry/whats-new-in-microsoft-foundry-september-2026/)
- The 313,000 and 18,000 figures are from the Toolboxes page in the Foundry portal

---

Dileepa Rajapaksa, Microsoft MVP for Microsoft Foundry. Follow for more on building agents with Azure.
