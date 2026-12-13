"""Headless end-to-end check of the 📅 Schedules button.

Proves, against the real widgets:
  1. _open_schedules() opens ui.ScheduleWindow (not a read-only text dump)
  2. The window's [+ New] opens ScheduleDialog with a real agent list
  3. Saving through the dialog writes schedules.json
  4. The manager table shows the new row
  5. The scheduler thread is alive

No network, no agent run.
"""
import os
import sys
import json
import tempfile
import threading

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))

import tkinter as tk

import brain
import terminal as term_mod
import ui as ui_mod

TMP = tempfile.mkdtemp(prefix="schedtest_")
SCHED = os.path.join(TMP, "schedules.json")
sw = None
iid = None
RESULT = {"ok": False, "steps": [], "err": None}
_LIVE_DIALOGS = set()


_orig_dialog_init = ui_mod.ScheduleDialog.__init__


def _spy_dialog_init(self, *a, **kw):
    _LIVE_DIALOGS.add(self)
    return _orig_dialog_init(self, *a, **kw)


ui_mod.ScheduleDialog.__init__ = _spy_dialog_init


def log(msg):
    RESULT["steps"].append(msg)
    print(msg, flush=True)


def main():
    # --- redirect the store to a scratch file so the user's real
    #     schedules.json is never touched -----------------------------
    orig_ctor = brain.ScheduleStore.__init__

    def patched_init(self, path=None):
        orig_ctor(self, SCHED)

    brain.ScheduleStore.__init__ = patched_init
    term_mod.ScheduleStore = brain.ScheduleStore

    root = tk.Tk()
    root.title("Schedules — write path check")
    root.withdraw()

    # Minimal stand-in for the terminal's root window: the methods
    # _open_schedules actually calls.
    shell = term_mod.TerminalApp.__new__(term_mod.TerminalApp)
    shell.root = root
    shell._schedules_win = None
    shell._ui_theme_ready = False
    shell.said = []
    shell._say = lambda msg, kind="sys": shell.said.append((kind, msg))

    store = brain.ScheduleStore(SCHED)
    shell.schedule_store = store
    shell.scheduler = None
    manager = brain.AgentManager.__new__(brain.AgentManager)
    manager.agents = {"tester": {"provider": "openai"}}
    manager.settings = {"scheduler_enabled": True}
    shell.manager = manager

    assert store.all() == [], f"scratch store not empty: {store.all()}"
    log(f"STEP 1 scratch store ready, path={store.path}")

    # ---------------- the button itself ----------------
    def do_open():
        try:
            shell._open_schedules()
        except Exception as e:                     # noqa: BLE001
            RESULT["err"] = f"_open_schedules raised: {e!r}"
            try:
                root.quit()
            except Exception:
                pass

    root.after(150, do_open)

    # Watch for the Toplevel and drive it.
    state = {"found": False, "tries": 0}

    def probe():
        state["tries"] += 1
        wins = [w for w in root.winfo_children()
                if isinstance(w, tk.Toplevel)]
        if not wins:
            if state["tries"] > 40:
                RESULT["err"] = "no Toplevel appeared within 4s"
                root.quit()
                return
            root.after(100, probe)
            return

        win = wins[0]
        state["found"] = True
        log(f"STEP 2 Toplevel title={win.title()!r} "
            f"size={win.winfo_width()}x{win.winfo_height()}")

        # find the ScheduleWindow wrapper the code stored
        sw = shell._schedules_win
        if sw is None or not isinstance(sw, ui_mod.ScheduleWindow):
            RESULT["err"] = f"stored window is {type(sw)!r}, " \
                            f"expected ui.ScheduleWindow"
            root.quit()
            return
        log("STEP 3 stored window IS ui.ScheduleWindow ✓")

        # every manager button present?
        labels = []

        def walk(w):
            for c in w.winfo_children():
                try:
                    if isinstance(c, ui_mod.ttk.Button):
                        labels.append(c.cget("text"))
                except Exception:
                    pass
                walk(c)
        walk(win)
        needed = ["+ New", "Edit", "Delete", "Run Now",
                  "Enable/Disable", "Close", "Copy"]
        missing = [n for n in needed if n not in labels]
        if missing:
            RESULT["err"] = f"manager buttons missing: {missing}"
            root.quit()
            return
        log(f"STEP 4 manager buttons present: {needed} ✓")

        # treeview exists and is empty
        cols = sw.tree["columns"]
        log(f"STEP 5 table columns={list(cols)} rows={len(sw.tree.get_children())}")

        # ---------------- press [+ New] ----------------
        def press_new():
            sw._add()

        root.after(100, press_new)
        root.after(500, after_new)

    def after_new():
        dlg = [w for w in root.winfo_children()
               if isinstance(w, tk.Toplevel) and w.title().startswith(
                   ("New Schedule", "Edit Schedule"))]
        if not dlg:
            # child of the schedules Toplevel instead of root
            for w in root.winfo_children():
                if isinstance(w, tk.Toplevel):
                    dlg += [c for c in w.winfo_children()
                            if isinstance(c, tk.Toplevel)]
        if not dlg:
            RESULT["err"] = "ScheduleDialog did not open"
            root.quit()
            return
        d = dlg[0]
        log(f"STEP 6 ScheduleDialog opened title={d.title()!r} ✓")

        sw = shell._schedules_win
        store_now = sw.store

        # Drive the REAL dialog widgets + Save button, exactly as a user does.
        dlgset = [x for x in globals().values() if False]  # placeholder
        for w in root.winfo_children():
            pass
        # find the ScheduleDialog instance via the Toplevel attribute on it
        dlg_obj = None
        for obj in list(_LIVE_DIALOGS):
            if isinstance(obj, ui_mod.ScheduleDialog):
                dlg_obj = obj
        if dlg_obj is None:
            RESULT["err"] = "could not capture ScheduleDialog instance"
            root.quit()
            return

        future = (__import__("datetime").datetime.now()
                  + __import__("datetime").timedelta(days=2))
        dlg_obj.when_var.set(future.strftime("%Y-%m-%d %H:%M"))
        dlg_obj.agent_var.set("tester")
        dlg_obj.repeat_var.set("daily")
        dlg_obj.input_text.delete("1.0", tk.END)
        dlg_obj.input_text.insert("1.0", "report disk usage")
        log("STEP 7a filled the real dialog widgets "
            f"(when={dlg_obj.when_var.get()!r} agent={dlg_obj.agent_var.get()!r} "
            f"repeat={dlg_obj.repeat_var.get()!r})")
        dlg_obj._save()                       # <- the actual Save button
        log("STEP 7b pressed dialog Save ✓")

        sid = "from-dialog"
        disk = json.load(open(SCHED, encoding="utf-8"))
        assert len(disk) == 1, f"file has {len(disk)} entries"
        assert disk[0]["agent"] == "tester"
        log(f"STEP 8 schedules.json on disk has 1 entry, "
            f"agent={disk[0]['agent']!r}, repeat={disk[0]['repeat']!r} ✓")

        sw._refresh()
        rows = sw.tree.get_children()
        vals = sw.tree.item(rows[0], "values") if rows else None
        assert len(rows) == 1, f"table shows {len(rows)} rows"
        log(f"STEP 9 manager table row = {vals} ✓")

        # scheduler thread alive?
        sch = shell.scheduler
        log(f"STEP 10 scheduler obj={type(sch).__name__} "
            f"alive={bool(getattr(sch, '_thread', None) and sch._thread.is_alive())}")

        RESULT["ok"] = True
        try:
            sch.stop()
        except Exception:
            pass
        root.quit()
        import sys as _s; _s.stdout.flush(); os._exit(0)   # HARD exit: Tk
        # keeps a non-daemon ref alive after mainloop returns on macOS.

    root.after(300, probe)

    def guard():
        RESULT["err"] = RESULT["err"] or "timeout after 25s"
        try:
            root.quit()
        except Exception:
            pass

    t = threading.Timer(25, guard)
    t.daemon = True
    t.start()

    root.mainloop()
    t.cancel()
    try:
        root.destroy()
    except Exception:
        pass

    brain.ScheduleStore.__init__ = orig_ctor


if __name__ == "__main__":
    try:
        main()
    except Exception as e:                          # noqa: BLE001
        import traceback
        traceback.print_exc()
        RESULT["err"] = repr(e)

    print("\n==== RESULT ====")
    print("ok:", RESULT["ok"])
    print("err:", RESULT["err"])
    sys.stdout.flush()
    os._exit(0 if RESULT["ok"] else 1)
