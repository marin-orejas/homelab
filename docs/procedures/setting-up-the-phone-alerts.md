# Setting up the phone alerts

This page creates the Telegram bot that Alertmanager uses to send alerts to the phone, and the Healthchecks.io check that warns when the cluster goes silent. Run it once, before the first sync of Alertmanager.

## Prerequisites

- Telegram on the phone.
- A Healthchecks.io account.
- sops and the age key on the desktop, as [Encrypting a secret with SOPS](encrypting-a-secret-with-sops.md) says.

## Procedure

1. Open a chat with `@BotFather` in Telegram, send `/newbot`, and give the bot a name and a username. BotFather answers with the bot token.

2. Open a chat with the new bot and send `/start`, so that the bot can write to this chat.

3. Read the chat ID on the desktop. `read -rs` keeps the token out of the screen and the shell history:

   ```bash
   read -rs TELEGRAM_TOKEN
   curl -s "https://api.telegram.org/bot${TELEGRAM_TOKEN}/getUpdates" | jq '{ok, description, ids: [.result[]? | (.message // .my_chat_member).chat.id] | unique}'
   unset TELEGRAM_TOKEN
   ```

   The output is similar to:

   ```text
   {
     "ok": true,
     "description": null,
     "ids": [
       <chat-id>
     ]
   }
   ```

   Here `<chat-id>` is the chat ID, a positive number. An empty list means that the bot has no message yet, so send it one and run `curl` again.

4. Write the Secret in `kubernetes/infrastructure/monitoring/alertmanager-telegram.sops.yaml`:

   ```yaml
   ---
   apiVersion: v1
   kind: Secret
   metadata:
     name: alertmanager-telegram
   type: Opaque
   stringData:
     bot-token: <token>
     chat-id: "<chat-id>"
   ```

   Here `<token>` is the bot token from step 1. The quotes keep the chat ID a string, which `stringData` needs.

5. Encrypt the values in place:

   ```bash
   sops --encrypt --in-place kubernetes/infrastructure/monitoring/alertmanager-telegram.sops.yaml
   ```

6. Add a check in Healthchecks.io with the period of 1 minute and the grace time of 5 minutes. Its page shows the ping URL.

7. Add the Telegram integration in the Healthchecks.io project, and follow its steps in Telegram.

8. Write the Secret in `kubernetes/infrastructure/monitoring/alertmanager-healthchecks.sops.yaml`:

   ```yaml
   ---
   apiVersion: v1
   kind: Secret
   metadata:
     name: alertmanager-healthchecks
   type: Opaque
   stringData:
     ping-url: <ping-url>
   ```

   Here `<ping-url>` is the ping URL from step 6.

9. Encrypt the values in place:

   ```bash
   sops --encrypt --in-place kubernetes/infrastructure/monitoring/alertmanager-healthchecks.sops.yaml
   ```

## Verification

- Send a test alert from the Alertmanager pod, after Argo CD syncs the change:

  ```bash
  kubectl -n monitoring exec alertmanager-kube-prometheus-stack-alertmanager-0 -c alertmanager -- \
    amtool alert add alertname=TestAlert severity=warning \
    --annotation=summary="Test from amtool" --alertmanager.url=http://localhost:9093
  ```

  The bot sends `TestAlert` to the phone within a minute, and a resolved message about 5 minutes later.

- Open the check in Healthchecks.io. It shows `up`, with a ping every minute from the Watchdog alert.

## Additional resources

- [Telegram Bot API](https://core.telegram.org/bots/api)
- [Alertmanager configuration](https://prometheus.io/docs/alerting/latest/configuration/)
- [Healthchecks.io documentation](https://healthchecks.io/docs/)
