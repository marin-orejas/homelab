# Setting up the phone alerts

This page creates the Telegram bot that Alertmanager uses to send alerts to the phone. Run it once, before the first sync of Alertmanager.

## Prerequisites

- Telegram on the phone.
- sops and the age key on the desktop, as [Encrypting a secret with SOPS](encrypting-a-secret-with-sops.md) says.

## Procedure

1. Open a chat with `@BotFather` in Telegram, send `/newbot`, and give the bot a name and a username. BotFather answers with the bot token.

2. Open a chat with the new bot and send `/start`, so that the bot can write to this chat.

3. Read the chat ID on the desktop. `read -rs` keeps the token out of the screen and the shell history:

   ```bash
   read -rs TELEGRAM_TOKEN
   curl -s "https://api.telegram.org/bot${TELEGRAM_TOKEN}/getUpdates" | jq '.result[0].message.chat.id'
   unset TELEGRAM_TOKEN
   ```

   The output is the chat ID, a positive number.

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

   Here `<token>` is the bot token from step 1, and `<chat-id>` is the number from step 3. The quotes keep the chat ID a string, which `stringData` needs.

5. Encrypt the values in place:

   ```bash
   sops --encrypt --in-place kubernetes/infrastructure/monitoring/alertmanager-telegram.sops.yaml
   ```

## Verification

- Send a test alert from the Alertmanager pod, after Argo CD syncs the change:

  ```bash
  kubectl -n monitoring exec alertmanager-kube-prometheus-stack-alertmanager-0 -c alertmanager -- \
    amtool alert add alertname=TestAlert severity=warning \
    --annotation=summary="Test from amtool" --alertmanager.url=http://localhost:9093
  ```

  The bot sends `TestAlert` to the phone within a minute, and a resolved message about 5 minutes later.

## Additional resources

- [Telegram Bot API](https://core.telegram.org/bots/api)
- [Alertmanager configuration](https://prometheus.io/docs/alerting/latest/configuration/)
