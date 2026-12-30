"""Runs a command-line script, answering its input() questions from the app."""
import importlib


def run_tool(module_name, answers, entry="main"):
    """Returns (succeeded, printed text)."""
    out = []
    queue = iter(answers)

    def fake_input(prompt=""):
        try:
            return next(queue)
        except StopIteration:
            raise RuntimeError(f"The script asked an extra question: {prompt}")

    def fake_print(*values, sep=" ", end="\n", **_):
        out.append(sep.join(map(str, values)) + end)

    ok = True
    try:
        module = importlib.import_module(f"scripts.{module_name}")
        # Module-level names take priority over the built-in ones
        module.input, module.print = fake_input, fake_print
        getattr(module, entry)()
    except SystemExit as e:
        ok = e.code in (None, 0)
    except Exception as e:
        ok = False
        out.append(f"Error: {e}\n")

    # Leave out the text menus that the screen already replaces
    lines = [line for line in "".join(out).splitlines()
             if line.strip() and "===" not in line and line != "Lyrics resync"
             and not line.lstrip()[:3] in ("1) ", "2) ", "3) ")
             and not line.endswith("?")]
    return ok, "\n".join(lines) or "Finished."
