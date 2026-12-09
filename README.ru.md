# Melara Python SDK

[English](https://github.com/melaralabs/melara-python/blob/main/README.md) | Русский

Официальный Python-клиент для Melara API с синхронным и асинхронным интерфейсами, стримингом и realtime-сессиями. Требуется Python 3.10 или новее.

```bash
pip install melara
```

## Быстрый старт

```python
import os
from melara import Melara

with Melara(api_key=os.environ["MELARA_API_KEY"],
            app_name="Example app", app_url="https://app.example") as client:
    result = client.chat.send(
        model="your-model-id",
        messages=[{"role": "user", "content": "Привет"}],
    )
    print(result.choices[0].message.content)
```

## Конфигурация

По умолчанию клиент обращается к API Melara. Чтобы задать другой базовый URL, передайте `server_url` или установите переменную окружения `MELARA_BASE_URL` (включая `/v1`). Явно переданный параметр имеет приоритет над окружением. API-ключ берется из `api_key` или `MELARA_API_KEY`; можно также передать функцию, возвращающую ключ для каждого запроса.

Параметры `app_name` и `app_url` идентифицируют ваше приложение в каждом запросе (заголовки `X-Melara-App-Name` и `X-Melara-App-Url`) и могут переопределяться в отдельном вызове.

## Таймауты и повторы

Клиент не ограничивает время ожидания ответа; лимит применяется только на установку соединения (10 секунд). Чтобы задать собственный таймаут, передайте `timeout_ms` в клиент или конкретный вызов.

Запросы chat, responses, embeddings, images, speech, transcription и models при статусе 429 или серверной ошибке (500, 502, 503) повторяются до 10 секунд с учетом паузы, указанной сервером; если пауза превышает 10 секунд, ошибка возвращается сразу. Остальные ошибки (например, модель не найдена) и уже тарифицированные запросы генерации изображений не повторяются. Неудавшееся подключение повторяется; таймаут или разрыв соединения после отправки запроса никогда не повторяется, чтобы исключить двойную тарификацию. Realtime-сессии не повторяются. Передайте `retry_config=None`, чтобы отключить повторы, или собственный `RetryConfig`.

## Возможности

- `chat.send` и `responses.send` (`beta.responses` сохранен как устаревший псевдоним)
- `call_model` и `call_model_async` для многошаговых циклов с инструментами, подтверждениями, клиентскими инструментами и стримингом событий
- `search.create` для веб-поиска
- `embeddings.generate`
- `models.list` (поддерживает `include_metadata=True`), возвращает список моделей в `response.result`
- `images.generate` (URL или base64)
- `tts.create_speech` для синтеза речи
- `stt.create_transcription_multipart` для расшифровки аудиофайлов
- `client.realtime` для голосовых и текстовых сессий в реальном времени
- `melara.testing.ScriptedMelara` для детерминированных офлайн-тестов без сетевых запросов

У каждого метода есть асинхронный вариант с суффиксом `_async`.

## Гардрейлы

Чтобы применить сохраненные в рабочем пространстве гардрейлы к одному запросу, укажите их имена: `guardrails=["strict-pii"]` в запросах chat, responses, embeddings, images, speech и transcription. Именованные гардрейлы дополняют правила ключа и рабочего пространства и не могут их ослаблять. Для транскрибации применяются правила моделей, маршрутизации, приватности и лимитов; аудио и текст расшифровки не фильтруются. В realtime-сессиях действуют правила ключа и рабочего пространства.

Для управления гардрейлами создайте клиент с ключом управления и используйте `client.guardrails`:

```python
admin = Melara(api_key=os.environ["MELARA_MANAGEMENT_KEY"])
listed = admin.guardrails.list(workspace_id=workspace_id)
admin.guardrails.create(workspace_id=workspace_id, name="strict-pii", require_zdr=True)
```

Доступны также методы `get`, `update`, `delete`, `catalog`, `set_assignments`, `add_pattern`, `remove_pattern` и `test`. Ответ возвращается как декодированный JSON.

Delete Guard и Comment Guard настраиваются в сохраненном гардрейле и проверяют вызовы инструментов модели до того, как приложение их выполнит:

```python
admin.guardrails.create(
    workspace_id=workspace_id,
    name="strict-tools",
    delete_guard={"action": "block"},
    comment_guard={"action": "refuse", "max_lines": 2},
    shell_tools=["run_script"],
)
```

`shell_tools` задает ваши собственные shell-инструменты, а `None` отключает конкретную защиту. Secrets Guard включается через запись `secrets` в `content_filter_builtins`; при обновлении требуется `expected_revision`.

## Стриминг

Передайте `stream=True` в `chat.send` или `responses.send` и переберите поток. Используйте поток как контекстный менеджер или закрывайте его вручную. Если вы передаете собственный HTTPX-клиент, его закрытие и таймауты остаются на вашей стороне.

## Realtime

`client.realtime.connect(model=...)` открывает серверную голосовую или текстовую сессию. Отправляйте события словарями и читайте входящие события в цикле. Нормальное закрытие завершает итерацию; аварийное закрытие вызывает `RealtimeError` с полями `code` и `reason`. Для asyncio используйте `connect_async`.

```python
with Melara(api_key=os.environ["MELARA_API_KEY"]) as client:
    with client.realtime.connect(model="your-realtime-model") as session:
        session.send({"type": "response.create", "response": {"output_modalities": ["text"]}})
        for event in session:
            if event["type"] == "response.output_text.delta":
                print(event["delta"], end="")
            if event["type"] == "response.done":
                break
```

Для браузера вызовите `client.realtime.client_secrets.create(model=...)` на сервере и передайте полученные `value` и `url` на страницу. Короткоживущий секрет открывает одну сессию без раскрытия вашего API-ключа.

## Ошибки

```python
from melara import errors

try:
    result = client.chat.send(model="your-model-id", messages=[])
except errors.PaymentRequiredResponseError as error:
    print(error.data.error.code)  # например, no_credits или credits_exhausted
```

Ошибки содержат код Melara, сообщение, HTTP-статус, заголовки и исходный ответ. Детали ошибок предназначены для разработчиков; конечным пользователям показывайте собственные сообщения.

## Лицензия

Apache-2.0
