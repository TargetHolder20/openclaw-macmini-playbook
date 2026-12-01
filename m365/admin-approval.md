# Microsoft 365 admin approval for John and Neal

Both agents use Softeria's **MS 365 MCP Server** (`@softeria/ms-365-mcp-server`) and sign in with their own Atlatron Microsoft 365 accounts. Sign-in currently stops at **"Need admin approval"** (`AADSTS90094`) because the Atlatron tenant needs an admin to approve the app first.

## One link or two?

- Softeria publishes one multi-tenant app: **"MS 365 MCP Server" by Softeria AS**, client ID `084a3e9f-a9f4-43f7-89f9-d229cf97853e`.
- An admin approval (admin consent) applies to the **whole tenant**, not to one user. If both agents use that client ID, **one approval covers both John and Neal**, provided Neal requests no permissions beyond the list below.
- The agents still stay separate. Each one keeps its own install, its own Microsoft account, its own sign-in and its own token cache on its own Mac mini. Neither agent can use the other's mailbox unless that mailbox is explicitly shared with it in Exchange.
- **Neal: check this first.** In your saved `ms365` MCP server, look at the `MS365_MCP_CLIENT_ID` environment value.
  - If it's **unset**, or set to `084a3e9f-a9f4-43f7-89f9-d229cf97853e`, the link below covers you. Also make sure your scopes are a subset of the list below. If you need more, tell Matthias so he can ask Nicklas to add them to the link before it goes to the admin.
  - If you registered **your own app** in Entra (a different client ID), you need your own link. Use the template at the bottom.

## Link to send the admin (covers both, as above)

Tenant: Atlatron ApS, `0077a960-e355-4fa0-8873-07f5f1c4faa6`. The link contains no secrets. It only works for someone signed in with an Atlatron admin role: Global Administrator, Privileged Role Administrator, Cloud Application Administrator or Application Administrator.

```
https://login.microsoftonline.com/0077a960-e355-4fa0-8873-07f5f1c4faa6/v2.0/adminconsent?client_id=084a3e9f-a9f4-43f7-89f9-d229cf97853e&scope=openid%20profile%20offline_access%20https%3A%2F%2Fgraph.microsoft.com%2FUser.Read%20https%3A%2F%2Fgraph.microsoft.com%2FPeople.Read%20https%3A%2F%2Fgraph.microsoft.com%2FMail.ReadWrite%20https%3A%2F%2Fgraph.microsoft.com%2FMail.Read.Shared%20https%3A%2F%2Fgraph.microsoft.com%2FMail.ReadWrite.Shared%20https%3A%2F%2Fgraph.microsoft.com%2FMail.Send%20https%3A%2F%2Fgraph.microsoft.com%2FMail.Send.Shared%20https%3A%2F%2Fgraph.microsoft.com%2FMailboxSettings.Read%20https%3A%2F%2Fgraph.microsoft.com%2FMailboxSettings.ReadWrite%20https%3A%2F%2Fgraph.microsoft.com%2FCalendars.ReadWrite%20https%3A%2F%2Fgraph.microsoft.com%2FCalendars.Read.Shared%20https%3A%2F%2Fgraph.microsoft.com%2FCalendars.ReadWrite.Shared%20https%3A%2F%2Fgraph.microsoft.com%2FContacts.ReadWrite%20https%3A%2F%2Fgraph.microsoft.com%2FTasks.ReadWrite%20https%3A%2F%2Fgraph.microsoft.com%2FFiles.ReadWrite%20https%3A%2F%2Fgraph.microsoft.com%2FFiles.Read.All%20https%3A%2F%2Fgraph.microsoft.com%2FSites.Read.All%20https%3A%2F%2Fgraph.microsoft.com%2FSites.ReadWrite.All&redirect_uri=http%3A%2F%2Flocalhost&state=atlatron-openclaw-ms365
```

### Permissions it approves (18 Microsoft Graph delegated permissions)

`User.Read`, `People.Read`, `Mail.ReadWrite`, `Mail.Read.Shared`, `Mail.ReadWrite.Shared`, `Mail.Send`, `Mail.Send.Shared`, `MailboxSettings.Read`, `MailboxSettings.ReadWrite`, `Calendars.ReadWrite`, `Calendars.Read.Shared`, `Calendars.ReadWrite.Shared`, `Contacts.ReadWrite`, `Tasks.ReadWrite`, `Files.ReadWrite`, `Files.Read.All`, `Sites.Read.All`, `Sites.ReadWrite.All`. It also includes `openid`, `profile` and `offline_access` for sign-in.

"Delegated" means the app can only act as the signed-in user, and only within what that user can already access.

## Note to forward to the admin

> Please open this link and sign in with an Atlatron admin account (Global Administrator, Privileged Role Administrator, Cloud Application Administrator or Application Administrator). It approves "MS 365 MCP Server" by Softeria AS for our tenant, so our two OpenClaw assistants, John (Nicklas) and Neal (Matthias), can each use their own Microsoft 365 account. That covers mail, calendar, contacts, To Do, OneDrive and SharePoint, plus mailboxes and calendars shared with them, with read and write access including sending mail. Click **Accept**. Afterwards your browser opens a "localhost" page that doesn't load. That's expected, and the approval has already been saved.

## Recommended hardening, right after approving

Without this step, any Atlatron user could sign in to this app. To restrict it to the two agents:

1. Go to **Entra admin center → Enterprise applications → MS 365 MCP Server → Properties** and set **Assignment required** to **Yes**.
2. Then open **Users and groups**, and add John's and Neal's Microsoft 365 accounts.

## Template: separate link for an agent with its own app registration

Replace `<CLIENT_ID>` with your own app's client ID. Keep the scope list in line with what your server requests, and use a redirect URI registered on your app.

```
https://login.microsoftonline.com/0077a960-e355-4fa0-8873-07f5f1c4faa6/v2.0/adminconsent?client_id=<CLIENT_ID>&scope=<URL-encoded space-separated scopes>&redirect_uri=<URL-encoded registered redirect URI>&state=atlatron-openclaw-ms365
```

## After approval (each agent on its own machine)

1. Sign in once with the same binary and settings as your saved `ms365` server:
   `node node_modules/@softeria/ms-365-mcp-server/dist/index.js --org-mode --login`
   Run it from the server's install directory, with the same `MS365_MCP_*` environment values.
2. Turn the server on with `openclaw mcp enable ms365`.
3. Probe it, and run one read-only test (for example, list the 5 newest inbox messages).
