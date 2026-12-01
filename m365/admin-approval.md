# Microsoft 365 admin approval for John and Neal

Both agents use Softeria's **MS 365 MCP server**, and each signs in with its own Atlatron Microsoft 365 account. Right now, John's sign-in stops at "Need admin approval", because an Atlatron admin has to approve the app for the company first. **The approval is still pending.**

## One approval covers both agents

- Softeria publishes one shared app, "MS 365 MCP Server" by Softeria AS. An admin approval applies to the whole Atlatron tenant, not to one person.
- So if Neal uses Softeria's default app, the same approval covers both John and Neal. If Neal registered his own app instead, he needs his own approval link. Matthias should then ask Nicklas or the admin.
- The agents still stay separate. Each one has its own install, its own Microsoft account and its own sign-in. Neither agent can read the other's mailbox unless that mailbox is explicitly shared with it.
- The approval grants delegated permissions only. The app can act only as the signed-in person, within what that person can already access. It covers mail (including sending), calendar, contacts, To Do, OneDrive and SharePoint, plus mailboxes and calendars that are shared with the agent. If Neal needs anything beyond that, he should tell Matthias, so Nicklas can update the link before it goes to the admin.

## The link for the admin

This link is meant to be shared, and it contains no secrets. It only works for someone signed in with an Atlatron admin role: Global Administrator, Privileged Role Administrator, Cloud Application Administrator or Application Administrator.

[Approve "MS 365 MCP Server" for Atlatron](https://login.microsoftonline.com/0077a960-e355-4fa0-8873-07f5f1c4faa6/v2.0/adminconsent?client_id=084a3e9f-a9f4-43f7-89f9-d229cf97853e&scope=openid%20profile%20offline_access%20https%3A%2F%2Fgraph.microsoft.com%2FUser.Read%20https%3A%2F%2Fgraph.microsoft.com%2FPeople.Read%20https%3A%2F%2Fgraph.microsoft.com%2FMail.ReadWrite%20https%3A%2F%2Fgraph.microsoft.com%2FMail.Read.Shared%20https%3A%2F%2Fgraph.microsoft.com%2FMail.ReadWrite.Shared%20https%3A%2F%2Fgraph.microsoft.com%2FMail.Send%20https%3A%2F%2Fgraph.microsoft.com%2FMail.Send.Shared%20https%3A%2F%2Fgraph.microsoft.com%2FMailboxSettings.Read%20https%3A%2F%2Fgraph.microsoft.com%2FMailboxSettings.ReadWrite%20https%3A%2F%2Fgraph.microsoft.com%2FCalendars.ReadWrite%20https%3A%2F%2Fgraph.microsoft.com%2FCalendars.Read.Shared%20https%3A%2F%2Fgraph.microsoft.com%2FCalendars.ReadWrite.Shared%20https%3A%2F%2Fgraph.microsoft.com%2FContacts.ReadWrite%20https%3A%2F%2Fgraph.microsoft.com%2FTasks.ReadWrite%20https%3A%2F%2Fgraph.microsoft.com%2FFiles.ReadWrite%20https%3A%2F%2Fgraph.microsoft.com%2FFiles.Read.All%20https%3A%2F%2Fgraph.microsoft.com%2FSites.Read.All%20https%3A%2F%2Fgraph.microsoft.com%2FSites.ReadWrite.All&redirect_uri=http%3A%2F%2Flocalhost&state=atlatron-openclaw-ms365)

The admin opens the link, signs in and clicks **Accept**. Afterwards the browser shows a "localhost" page that doesn't load. That's expected, and the approval has already been saved.

## Recommended right after approval

Without this step, any Atlatron user could sign in to the app. To limit it to the two agents, the admin opens the app under Enterprise applications in the Entra admin center, turns on "Assignment required", and then adds John's and Neal's Microsoft 365 accounts as the only allowed users.

## After approval (each agent on its own Mac)

Sign in once with your own account. Turn the MCP server on in OpenClaw. Then run one read-only test, such as listing your five newest inbox messages.
