import io
import sys
import json
import traceback
import textwrap
from userbot import utils
from userbot.manager import Module, command


def _quote_block(text: object) -> str:
    """Returns text prefixed for MAX quote element rendering."""
    lines = str(text).splitlines() or [""]
    return "\n".join(f"> {line}" for line in lines)


class EvalModule(Module):
    """Execute Python code and inspect raw message JSON."""

    @command(name="e", prefix=".")
    async def eval_cmd(self, event):
        if not event.is_self:
            return

        code = event.args_raw.strip()
        if not code:
            await event.edit(
                "[MaxIM] — Eval\n"
                "Использование:\n"
                ".e <python код>\n"
                ".e r — JSON реплайнутого сообщения"
            )
            return

        # --- .e r  — dump raw JSON of the replied-to message ---
        if code == "r" or code.startswith("r "):
            if not event.reply_msg_id and not event.replied_message:
                await event.edit(
                    "[MaxIM] — Eval\n"
                    "❌ Реплайни на сообщение и напиши .e r"
                )
                return

            data = event.replied_message or {
                "replyMsgId": event.reply_msg_id,
                "note": "MAX не прислал тело реплайнутого сообщения в update. Ниже raw update команды.",
                "raw": event.raw_data,
            }
            raw = json.dumps(data, indent=2, ensure_ascii=False, default=str)
            output = utils.truncate(raw, 3500)
            await event.edit(
                "[MaxIM] — Eval (raw JSON)\n"
                f"{_quote_block(output)}"
            )
            return

        # --- .e <python code>  — execute arbitrary python ---
        # Prepare a safe local context with useful references
        local_vars = {
            "event": event,
            "client": self.client,
            "db": self.db,
            "manager": self.client.plugin_manager,
            "r": event.replied_message,
            "reply": event.replied_message,
            "raw": event.raw_data,
            "json": json,
            "utils": utils,
        }
        global_vars = {
            "__builtins__": __builtins__,
            **local_vars,
        }

        # Capture stdout
        old_stdout = sys.stdout
        sys.stdout = buffer = io.StringIO()

        try:
            # Try eval first (single expression), then exec (statements)
            try:
                result = eval(code, global_vars, local_vars)
            except SyntaxError:
                # Wrap in async function to support await
                wrapped = (
                    "async def __eval_fn__():\n"
                    + textwrap.indent(code, "    ")
                )
                exec(wrapped, global_vars, local_vars)
                result = await local_vars["__eval_fn__"]()

            printed = buffer.getvalue()
            output_parts = []
            if printed:
                output_parts.append(printed.rstrip())
            if result is not None:
                if isinstance(result, (dict, list)):
                    output_parts.append(json.dumps(result, indent=2, ensure_ascii=False, default=str))
                else:
                    output_parts.append(repr(result))

            output = "\n".join(output_parts) if output_parts else "✅ Выполнено (нет вывода)"

        except Exception:
            output = traceback.format_exc()
        finally:
            sys.stdout = old_stdout

        output = utils.truncate(output, 3500)
        await event.edit(
            "[MaxIM] — Eval\n"
            f"Код: {utils.truncate(code, 100)}\n"
            "Вывод:\n"
            f"{_quote_block(output)}"
        )
