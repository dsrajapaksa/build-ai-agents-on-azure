# Voice Agent on a Real Phone Number: Setup Guide

A voice agent in Microsoft Foundry can answer an ordinary phone number. Foundry runs the speech and the real-time model, and a Twilio number hands it the calls, so there's no call centre software or speech pipeline to host. This guide repeats the build from my video: a Foundry resource, the permission you actually need, a voice agent, phone tools (keypad entry, transfer to a person, end call), a Twilio number, and call replay.

**You need:**

- An Azure subscription and a resource group
- The **Foundry User** role on the Foundry resource (step 2)
- A **paid** Twilio account with a voice number (step 6). A trial account can't own a number.
- A phone to call from, and a second number that can take a transfer

## Step 1: Create the Foundry resource

1. In the Azure portal, create a **Foundry** resource. I used a resource group for demos and **Southeast Asia**, which supports voice agents. Check the region list for your own choice.
2. Name the resource and the first project.
3. Leave **Application Insights** on. That's where your call traces go.
4. Keep **public network access** on. Phone channels don't work with network-isolated projects yet (virtual network injection or public access disabled).

## Step 2: Get the right permission

Being a Contributor on the subscription isn't enough to build agents or use the voice models. You'll see "Principal does not have access to API/Operation" when you pick a model or a voice.

1. On the **Foundry resource** (not just the project), open **Access control (IAM)** > **Add role assignment**.
2. Choose **Foundry User** and assign it to **your own user account**, not to the resource's managed identity.
3. Refresh your sign-in (sign out and back in) so the new role takes effect.

## Step 3: Build the voice agent

1. In Foundry, **Agents** > **New agent** > **Build an agent**. Name it (the demo uses `ep09-support-line`).
2. Set the interaction mode to **Voice**. You can't change this later.
3. Describe the goal in one sentence. Mine:

   ```
   A support line for a managed IT provider that checks ticket status and transfers to an engineer.
   ```

4. Foundry writes the instructions and the greeting for you, including guardrails such as never inventing a ticket status. Review them.

## Step 4: Pick the model and the voice

| Setting | My choice | Why |
|---|---|---|
| Model | `gpt-realtime-2.1` | About 800 ms per reply. The mini model is cheaper but about 1.3 s, and on a phone call you can hear the gap. |
| Voice | Ava Dragon HD | Natural voice for a support line |

Test it in the playground with your microphone before you add the phone.

## Step 5: Add the phone tools

The phone system tools weren't in the portal when I built this, so I added them with a short script in Cloud Shell: [`add_phone_tools.py`](add_phone_tools.py). It reads the agent's latest version, adds three system tools, turns on conversation storage, and saves a new version.

| Tool | What it does |
|---|---|
| `collect_dtmf` | Listens for keypad digits (the demo waits up to 90 s) |
| `transfer` | Rings a target named `engineer` (sequential routing, 25 s ring) |
| `end_conversation` | Hangs up after the agent's goodbye |

`store: true` keeps transcripts and audio, which is what makes call replay possible.

```bash
export PROJECT_ENDPOINT="https://<resource>.services.ai.azure.com/api/projects/<project>"
export AGENT_NAME="ep09-support-line"
export TRANSFER_NUMBER="+15555550100"
python3 add_phone_tools.py
```

For the demo, the agent's instructions hold three sample tickets, plus rules for the tools, for example:

```
Ticket status lookups need the ticket number. Start collect_dtmf, wait until it reports
listening, then ask the caller to type the ticket number and press #.
Demo tickets: 4821, 5310 and 7702, each with a one-line status written here.
Never invent a status for any other number.
If the caller asks for a person or the issue is urgent, say you're connecting them
and use transfer with target=engineer.
When the caller is done, say goodbye and call end_conversation in the same response.
```

In production, replace the sample tickets with an MCP tool that calls your ticketing system.

## Step 6: Get a Twilio number

Foundry offers three ways to connect a phone system:

| Option | Use it when |
|---|---|
| **Twilio** | You want to use numbers from your Twilio account (this guide) |
| **Direct SIP** (preview) | You have a PBX, an SBC or a carrier trunk |
| **Microsoft Teams Phone** | You want calls from Teams auto attendants and queues |

A Twilio **trial** number is shared and owned by Twilio, so Foundry can't route its calls, and trial accounts can't buy one. Upgrade the Twilio account, then **Phone Numbers** > **Buy a number** with **Voice** capability. It costs a small monthly fee.

## Step 7: Connect the number in Foundry

1. Open the agent > **Channels** > **Phone numbers** > **Add a number** > **Twilio**.
2. Create the connection with your Twilio **Account SID** and **Auth Token** (from the Twilio console). Make sure both come from the same Twilio account.
3. Pick your number and add it.
4. In Twilio, the number's voice webhook now points to Foundry. Nothing else to configure.

## Step 8: Call it

Call the number. In my test the agent greeted me, started keypad collection, read back ticket 4821's status, and when I asked for a human it transferred the call to the engineer's phone.

## Step 9: Replay the call

1. Open the agent > **Traces**. My 83-second call cost about four cents.
2. **Trajectory** breaks every turn into speech to text, the model, and the HD voice, with timings, so you can see where latency comes from.
3. **User view** has the full transcript with audio for every turn, and you can download the whole call recording.

## Where to use it

- After-hours support: status questions, and urgent calls routed to the on-call engineer
- Appointment booking and reminders (outbound calls and campaigns are in preview)
- Front desk and routing: replace a "press one, press two" menu with a conversation
- On Teams Phone, if your organization already uses it, instead of Twilio

Keep a human in the loop: the transfer tool is your safety net.

## Gotchas

- **Foundry User on the resource, for your user:** project-level roles or the managed identity aren't enough.
- **Twilio trial numbers don't work:** upgrade and buy a voice number.
- **Account SID and Auth Token must match:** both from the same Twilio account.
- **Public network access:** phone channels don't work in network-isolated projects.
- **Turn on `store: true`** or there's nothing to replay.

## Sources

- [Integrate telephony channels with a voice agent](https://learn.microsoft.com/azure/foundry/agents/how-to/voice-agent-telephony-channels)
- [Configure system tools for a voice agent](https://learn.microsoft.com/azure/foundry/agents/how-to/voice-agent-system-tools)
- [Connect a voice agent through SIP](https://learn.microsoft.com/azure/foundry/agents/how-to/voice-agent-telephony-channels-sip)
- [Configure a voice agent](https://learn.microsoft.com/azure/foundry/agents/how-to/configure-voice-agent)
- [Voice agent observability](https://learn.microsoft.com/azure/foundry/agents/concepts/voice-agent-observability)
