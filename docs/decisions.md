# Decisions that look odd

**JSON files instead of a database.** One person, a few thousand jobs. The person can open, search and restore the files, a folder in a cloud drive syncs them, and a cloud run can copy them. The price is one lock for all and reading a file whole. `store.py` is the only door, so a database could replace it.

**No dependencies.** The scripts run on whatever computer the person has, started by a session that cannot always install something. The standard library is enough for HTTP, JSON and HTML. The one exception, the title gate, switches itself off when its packages are missing.

**The model names gaps, code gives the grade.** Asked for a score, a model gives another one on another day, and nobody can say why. Asked what the ad requires and whether the record holds it, it gives something that can be checked: the ad's own words. The rule that turns gaps into a decision is then readable, testable, and can be changed without asking again (`track.py regrade`).

**Doubt lets a posting pass.** A failed task, a missing text or a quote that is not in the ad never ends a job. A wrong pass costs one more check; a wrong drop is a job the person never hears of.

**A task is a file.** `screen.py` writes prompts and reads answers, and calls no model itself. The same flow works with the Workflow tool, with ordinary agents and in the tests, where a function plays the agent. A run that breaks off goes on from its files.

**Verdicts are not stored.** An employer's verdict and a job's stage are worked out on every read, from findings and rules. When the person changes a rule, everything follows at once and nothing has to be migrated.

**"Discuss" does not stop an application.** A finding the person has to judge is shown when the employer answers. Most never do, and the question would have been for nothing. Only "exclude" stops an application, and the scripts enforce it: no brief is written.

**LinkedIn is read in the browser only.** A script that calls it is blocked quickly and breaks its rules. An agent reads a few pages in the person's own Chrome, slowly. Whatever a run does not reach waits for the next one.

**No screenshots.** A page as text costs a fraction of a picture and shows no more than needed. A hook refuses screenshots in the job-search folder, because a sentence in a prompt was not enough. A run without the person's computer starts in an empty folder, so there an open run is the sign; its cloud browser may still picture one part of a page, which a check the person allowed needs.

**Two pages instead of an app.** The pages are drawn from the records and can be thrown away. The only thing that comes back is an answer on the Questions page. A click there is an answer; typed text is read by Claude first.

**The profile is another plugin.** Name, contact and permissions are the person's, not the job search's, and other plugins need them too. cenk-base keeps them and checks each setting against a list.

**A run takes the newest cenk-base, but only one that fits.** cenk-base moves its branch `stable` only after this plugin's tests passed with it, and a run tries it on a made-up profile before using it, the session's own copy (`CENK_BASE`) too. Otherwise it takes a fixed commit: a change over there may be late, but it never stops a run.

**Some boxes are never ticked, whatever the settings say.** Signatures, terms and declarations bind the person. A program that ticks them can only be wrong in a way that hurts somebody else. The form is handed over at that step.
