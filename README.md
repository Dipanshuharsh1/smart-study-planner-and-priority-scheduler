# Smart Study Planner and Priority Scheduler

A desktop app for students to track study tasks, see which one to do first, and get an automatic day-by-day study plan based on deadlines and free time. Built with **Python** and **Tkinter** (single file, no extra libraries needed).

## Features

- **Task manager**: add, edit, delete, and mark tasks as completed. Each task has a subject, task name, deadline, difficulty (1-5) and estimated hours (1-20).
- **Priority ranking**: pending tasks are ranked automatically, and the app tells you what to focus on first.
- **Smart schedule**: enter your free study hours for each day of the week and the app builds a daily plan. The plan updates as you type.
- **Deadline check**: warns you about overdue tasks and about deadlines you do not have enough free time to meet.
- **Report**: shows total, completed and pending tasks, hours left, and a bar view of hours per subject.
- **Auto-save**: tasks are saved in `tasks.csv` next to the program and loaded again on the next run.

## How the priority score works

Every pending task gets a score, and a higher score means do it sooner:

```
score = urgency x 2  +  difficulty x 1.5  +  hours x 0.5
```

| Days left until deadline | Urgency |
|--------------------------|---------|
| 1 day or less (or overdue) | 10 |
| 2 to 3 days | 7 |
| 4 to 7 days | 4 |
| More than 7 days | 1 |

If two tasks have the same score, the one with the earlier deadline comes first.

## How the schedule works

1. Tasks are taken in priority order.
2. For each day, starting today, the app fills your free hours with the highest-priority tasks first.
3. A task is not scheduled after its deadline.
4. Anything that does not fit is shown under **Not fully scheduled**, so you know you are short on time.

## Requirements

- Python 3.8 or newer
- Tkinter (comes with the standard Python installer on Windows and macOS)

No `pip install` is needed.

## How to run

1. Download or clone this repository.
2. Open a terminal in the project folder.
3. Run:

```bash
python study_planner.py
```

On some systems you may need to use `python3 study_planner.py`.

## How to use

1. Click **+ Add task** and fill in the subject, task, deadline (`YYYY-MM-DD`), difficulty and hours.
2. Open the **Ranking** tab to see what to do first.
3. Open the **Schedule** tab, enter your free hours for each weekday, and read your plan and the deadline check.
4. Select a task in the **Tasks** tab to edit it, delete it, or mark it as done.
5. Open the **Report** tab to see your progress.

## Project structure

```
smart-study-planner-and-priority-scheduler/
├── study_planner.py   # the whole application
├── tasks.csv          # created automatically when you add your first task
└── README.md
```

## Concepts used

- Python functions, lists, dictionaries and sorting with custom keys
- File handling with the `csv` module
- Date calculations with `datetime`
- Input validation and error handling
- GUI programming with Tkinter / ttk

## Author

GitHub: [Dipanshuharsh1](https://github.com/Dipanshuharsh1)
