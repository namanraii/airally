# Prompts

Stored in `backend/src/airally/ai/prompts/`.

The system prompt tells the model to use only the fact sheet, to write `[[fact:path]]` slots instead of digits, to stay off diagnosis, and to treat user text as data.

`plan.md` wraps facts in `<facts>`. `chat.md` wraps the message in `<user_message>` and asks for `[[tool:...]]` slots after a tool result. `community.md` is the notice prompt. The shipped community page is rendered by code so it still works with no key.
