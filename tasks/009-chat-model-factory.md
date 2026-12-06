# Add chat model factory

## Description

Add `build_chat_model(settings)` to `app/chains.py` returning a LangChain chat model via `init_chat_model`, using `settings.chat_model` (for example `openai:Gemma4`) and `settings.base_url`. This keeps the app local-first while allowing any installed provider.

## Files

- `app/chains.py`

## Checklist

- [ ] Import `init_chat_model` from `langchain.chat_models`
- [ ] Implement `build_chat_model(settings)` passing the model string and `base_url`
- [ ] Confirm the factory returns a chat model without contacting the server

## Verification

- Command: `python3 -c "from app.chains import build_chat_model; from app.config import load_config; print(type(build_chat_model(load_config())).__name__)"`
- Expect: `output contains ChatOpenAI`
- Manual: `none`

## Notes

Do not add retries or prompts here. `langchain-openai` is the default provider dependency; other providers only work if the user installs their package. Run the project checks before completion.
