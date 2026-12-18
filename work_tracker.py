import sys


def main():
    argv = sys.argv[1:]
    if "--worker" in argv:
        try:
            i = argv.index("--worker")
            task_id = int(argv[i + 1])
        except Exception:
            print("missing task id", file=sys.stderr)
            sys.exit(2)

        from worker import run_task_worker
        run_task_worker(task_id)
        return

    from gui_app import main_gui
    main_gui()


if __name__ == "__main__":
    main()