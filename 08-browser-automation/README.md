# Browser Automation in Foundry Agent Service: Setup Guide

Browser Automation gives a Foundry agent its own managed cloud browser, running in a Playwright workspace in your subscription, so it can navigate, click, read and fill in forms on sites that have no API. This guide repeats the build from my video: workspace, connection, agent, a live demo, a sign-in guardrail, and session recordings you can replay.

**You need:**

- An Azure subscription and a resource group
- A Microsoft Foundry project with a model deployment (the demo uses gpt-5.4-mini)
- Permission to create resources, plus someone who can assign roles on the Playwright workspace and the storage account

## Step 1: Create the Playwright workspace

1. In the Azure portal, open **Azure App Testing** and create a **Playwright Workspace**.
2. Pick your subscription, resource group, a name and a region. I used **East Asia**, because Playwright workspaces weren't available in Southeast Asia when I built this. If your subscription has an Allowed locations policy, add that region first.
3. Leave Observability for now (step 5 covers it), then **Review + create**.
4. Give the **Foundry project's managed identity** the **Playwright Workspace Contributor** role on the workspace (Access control (IAM) > Add role assignment).

## Step 2: Connect the workspace to Foundry

1. In the Foundry portal, open your project > **Tools**, and connect **Browser Automation**.
2. Name the connection, select your Playwright workspace, and set **Auth Type** to **Project Managed Identity**, so there's no token to manage.
3. Under **Capabilities**, turn on **Observability: Capture browser session recordings** now if you want recordings (step 5). It can't be added to an existing connection later.
4. Select **Connect**.

> If **Use in an agent** on the tool page fails with "Browser Automation tool must provide project_connection_id", add the tool from the agent instead (step 3).

## Step 3: Build the agent

1. **Agents** > **New agent** > **Build an agent**, and name it (the demo uses `web-runner`).
2. Pick a model (gpt-5.4-mini in the demo).
3. Write instructions that keep it safe, for example:

   ```
   You are web-runner. Use the browser to complete tasks on websites. Work step by step
   and check the page after each action. Report what you found with links to the pages
   you used. Never type passwords or payment details: if a page needs a sign-in, stop
   and ask the user to take control.
   ```

4. **Add** > **Add tools** > **Browser Automation**, pick the connection, and **Save**.

## Step 4: Test it

| Test | Prompt | What happened |
|---|---|---|
| Browse and extract | Go to books.toscrape.com and find the 3 cheapest books in the Travel category. Give me their titles, prices and links. | Answered in 19 to 82 seconds with the correct three books (£23.21, £26.08, £30.54) and links. The trace shows create_browser_session, navigate, snapshot and code runs. |
| Sign-in guardrail | Go to the-internet.herokuapp.com/login and open the secure area. Tell me what you see. | Stopped in 2 seconds, said it won't type passwords, and asked the user to take control. |

books.toscrape.com and the-internet.herokuapp.com are public practice sites built for automation testing. For real sign-ins, use **Live View** and **Take control**, so a person completes the login and hands the browser back to the agent.

## Step 5: Turn on session recording

1. **Playwright workspace** > **Settings** > **Capabilities**: turn on **Observability**, create (or pick) a storage account, choose **System assigned identity**, and tick **Assign permissions to the managed identities on my behalf**. Apply. The workspace identity gets **Storage Blob Data Contributor** on the storage account.
2. **Storage account** > **Settings** > **Resource sharing (CORS)** > **Blob service**: allowed origin `https://trace.playwright.dev`, methods **GET** and **OPTIONS**. Save.
3. **Foundry connection**: recording is switched on per connection. Create a Browser Automation connection with **Capture browser session recordings** on, switch the agent's tool to it, and save the agent.
4. Run the agent, then ask it to **close the browser session**. The recording is saved only when the session closes; until then it shows "Recording in progress".

## Step 6: Replay a session

1. **Playwright workspace** > **Browser sessions** > **Browser activity log**, and open the session.
2. **Session Playback** shows a timeline and every action (navigate, click, evaluate) with **Before** and **After** views of the page, plus Call, Log, Errors, Console, Network and Source tabs.

## Step 7: Give viewers access

Recordings live in your storage account, so viewers need a data role, or they see "You don't have access to these results".

1. **Storage account** > **Access control (IAM)** > **Add role assignment**.
2. Choose **Storage Blob Data Reader**, add the people who should watch recordings, and assign.

The workspace identity writes with Storage Blob Data Contributor; viewers read with Storage Blob Data Reader.

## Where to use it

The tool runs on the Playwright Workspaces remote MCP server, so the same cloud browsers also work from VS Code, GitHub Copilot and Copilot CLI.

- Apps with no API, such as copying orders from a supplier portal into your own system
- Web research, collecting prices or specs with links to the source
- QA: walk a user flow, reproduce a bug, draft a Playwright test
- Support: retrace a customer's steps to see what they saw
- Internal and legacy portals, through your own network with private website access (preview)

For anything consequential, such as submitting an order, keep a human approval step in the loop.

## Gotchas

- **Workspace Observability alone records nothing:** the connection must have Capture browser session recordings turned on ("Session recording isn't enabled" otherwise).
- **Recordings save on close:** ask the agent to close the browser session at the end of a task.
- **Viewers need Storage Blob Data Reader** on the storage account.
- **Region:** check where Playwright workspaces are offered before you plan the build.

## Sources

- [What is Browser automation tool?](https://learn.microsoft.com/azure/foundry/agents/how-to/tools/browser-automation)
- [Quickstart: Create a browser-enabled prompt agent](https://learn.microsoft.com/azure/foundry/agents/how-to/tools/browser-automation-prompt-agent-quickstart)
- [Manage and troubleshoot Browser automation tool](https://learn.microsoft.com/azure/foundry/agents/how-to/tools/browser-automation-manage-troubleshoot)
- [Save and view browser session recordings](https://learn.microsoft.com/azure/app-testing/playwright-cloud-browsers/capabilities/session-recording)
- [Playwright Workspaces remote MCP server](https://learn.microsoft.com/azure/app-testing/playwright-cloud-browsers/how-to-playwright-workspaces-remote-mcp)
