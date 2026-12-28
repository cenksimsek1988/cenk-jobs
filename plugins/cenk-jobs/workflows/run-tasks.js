// Runs the tasks of one stage with the Workflow tool: one agent a task. No rule, no prompt and no decision is here:
// scripts/screen.py writes the tasks in place of the word below (<folder>/run.js) and reads the answers from the run's
// journal, where each agent's label starts with its task's key: screen.py next <folder> --journal <file>.
export const meta = {
  name: 'run-tasks',
  description: "Runs the tasks scripts/screen.py wrote for one stage of the screening: one agent a task, no submitting",
  phases: [{ title: 'Tasks', detail: 'one agent a task; the answers are in the journal' }],
}
const tasks = args.tasks
const answers = await parallel(tasks.map(t => () => agent(t.prompt, {
  label: `${t.key} ${t.about}`.slice(0, 80), phase: 'Tasks', schema: t.schema, agentType: t.agent, model: t.model,
  effort: t.effort,
})))
return { tasks: tasks.length, failed: tasks.filter((t, i) => !answers[i]).map(t => t.key) }
