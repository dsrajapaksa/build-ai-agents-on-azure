# Azure AI Gateway Setup Guide

Azure AI Gateway puts one managed endpoint in front of your Microsoft Foundry models: apps call stable aliases with their own gateway key, and policies cap tokens, requests, cost and network access. This guide repeats the build from my video in six steps, about 30 minutes end to end.

**You need:**

- An Azure subscription and a resource group
- A Microsoft Foundry resource with at least one model deployment (the demo uses gpt-5.4-nano and gpt-5.4-mini)
- Contributor on the resource group, plus someone with Owner or User Access Administrator for one role assignment (step 2)

## Step 1: Create the gateway

1. Go to [ai.gateway.azure.com](https://ai.gateway.azure.com) and select **Create gateway**.
2. Enter a name, then pick your subscription, resource group and a region close to your users.
3. Open **Advanced** and keep the system-assigned managed identity switched on. The gateway uses it to reach Foundry, so no model keys are handed out. Choose public or private routing here too.
4. Select **Create gateway**. Provisioning takes a few minutes and ends on the gateway home page with a three-step checklist.

## Step 2: Connect Foundry models and create aliases

1. On the home page select **Add from Microsoft Foundry**. The gateway lists the Foundry resources and deployments in your subscription; authentication is managed identity.
2. Give each model an alias, a stable name apps call instead of the deployment name. The demo uses `chat-fast` (gpt-5.4-nano) and `chat-smart` (gpt-5.4-mini). You can later swap the model behind an alias without changing any app.
3. Select **Add models**. Both models appear on the Models page, and the aliases on the Aliases tab.

> **If you see a role warning:** the gateway tried to give its managed identity the **Foundry User** role on the Foundry resource, and your account isn't allowed to assign roles. Ask an Owner or User Access Administrator to assign Foundry User to the gateway's identity. It's a one-time step per gateway.

## Step 3: Give each app its own key

Open **Access**. For production, prefer identity-based access with Microsoft Entra ID; for a quick start, use API keys.

1. Select **Create API key** and name it after the app (the demo uses `support-bot`). Avoid sharing the built-in all-access key.
2. Copy the key and store it in Azure Key Vault.

This is a gateway key, not a Foundry key. If it leaks, you revoke that one key and your Foundry credentials never leave Azure.

## Step 4: Test in the playground

1. Open an alias (for example `chat-fast`) and select **Test in catalog**.
2. Switch the key to your app's key, so every call is tracked against that app.
3. Send a prompt. Each answer shows latency, token count and the model that actually served it.

## Step 5: Add policies

Open **Policies**, select **Add policy**, pick a type, choose the scope (whole gateway or specific aliases), set the values and create. Rate limits are counted per caller identity, so one noisy app can't starve the others. The demo values are deliberately tiny so the limits trip on camera.

| Policy | What it protects | Scope in demo | Demo value | What the caller gets |
|---|---|---|---|---|
| Token rate limit | Volume | chat-fast | 200 tokens per minute | HTTP 429 "Token limit exceeded" with a retry time |
| Request rate limit | Call frequency, retry storms, runaway agent loops | chat-smart | 3 requests per 60 seconds | HTTP 429 "Rate limit exceeded" |
| Cost limit | Budget (estimated model spend in USD) | chat-smart | Tiny daily budget, renews hourly to yearly | HTTP 403 "LLM cost quota exceeded" with the reset time |
| IP filter | Network access, for models and MCP servers | Whole gateway | Allow only 10.0.0.0/8 | HTTP 403 Forbidden; the request never reaches the model |

The cost limit also has an **Overrides** step, so specific API keys or Entra identities can get a higher or lower budget. Request rate limits are approximate: with 3 calls per 60 seconds, the 4th call still succeeded in my test and the 5th was blocked.

## Step 6: Call it from code

Select **Continue in code** on an alias for ready-made snippets: cURL, OpenAI SDK, LangChain, Vercel AI, GitHub Copilot SDK and Microsoft Agent Framework. In the OpenAI snippet the base URL is the gateway, the key comes from an environment variable, and the model is simply the alias (`chat-fast`). Same code, any model behind it, every policy applied.

## Gotchas and production tips

- **Foundry User role:** each new gateway's identity needs Foundry User on the Foundry resource. Without an Owner or User Access Administrator, model calls fail.
- **Policies only apply through the gateway:** apps must call the gateway runtime endpoint, never the backend model endpoint.
- **Prefer Entra ID over keys** for production, and keep any keys in Key Vault.
- **IP filter blocks the portal playground too** when your browser is outside the allowed range. Remove or widen it before testing from home.
- **Monitoring needs setup:** gateway logs and traces need an observability destination such as Application Insights, configured before you rely on them.

## Sources

- [Quickstart: Create an AI Gateway](https://learn.microsoft.com/azure/ai-gateway/quickstart-create-ai-gateway)
- [What is AI Gateway?](https://learn.microsoft.com/azure/ai-gateway/overview)
- [Configure Azure AI Gateway in your Foundry resources](https://learn.microsoft.com/azure/foundry/configuration/enable-ai-api-management-gateway-portal)
- [AI Gateway portal and in-product docs](https://ai.gateway.azure.com/docs)
