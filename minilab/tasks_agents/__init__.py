"""Three-level analysis of SWE-bench-Live lite: tasks (Level 1), agents (Level 2), tasks × agents (Level 3).

python -m minilab.scripts.tasks_agents_analysis      # → tasks_agents_analysis/<level>/<analysis>/{README.md,*.png,*.csv}

data.py loads the dataset, task tables, LLM labels and agent runs; tasks.py, agents.py and tasks_agents.py hold one
function per analysis (it saves figures and returns tables and values); analyses.yaml holds the text of every
analysis (question, reason, method, how to read, result) and README.md.j2 lays it out.
"""
