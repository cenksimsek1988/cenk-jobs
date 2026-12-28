# Practice: coding tasks and a quiz

Say the time that is left before the step, and stop warm-ups well before it. Begin with what the nearest step is likely to ask, then the weak points in `career-records/interview-lessons/`.

## Where

In the person's own practice project, never in the project that is open: `career.py get preferences.practice_project`. Not there yet: ask for its folder and base package once, then `career.py add preferences.practice_project '{"folder": "C:/dev/practice", "package": "io.github.janedoe.practice"}'`. The plugin never creates the project.

Java, Maven and JUnit 5, unless they name another language. Both files go into the test folder, in a package for the employer: `src/test/java/io/github/janedoe/practice/acme/`.

## A coding task

1. A pattern the person has not used is explained first, with a small example. Then its task.
2. Write two classes. Never a line of the solution.
   - The task: in its Javadoc the problem, one example and the time to aim for; one method `solve` with `// TODO` that returns `null` or `0`.
   - The test: one `@Test` for each example and edge case (empty, one item, unsorted, input left unchanged). Each fails on the empty task.
3. Before they code, the person says the plan and its cost aloud: "Sort by start, one pass: O(n log n)."
4. Stuck: a question or a hint, a smaller one first. The solution only when they give up.
5. Then `mvn -q test -Dtest=<Class>Test`, and a review in four lines: which tests fail, time and space, a simpler known way, names.

```java
/** Merge the overlapping intervals, sorted by start: [[1,3],[2,6],[8,10]] -> [[1,6],[8,10]]. 20 minutes. */
public class MergeIntervals {
    public int[][] solve(int[][] intervals) {
        return null; // TODO
    }
}

class MergeIntervalsTest {
    @Test
    void mergesOverlapping() {
        assertArrayEquals(new int[][] {{1, 6}, {8, 10}},
                new MergeIntervals().solve(new int[][] {{1, 3}, {2, 6}, {8, 10}}));
    }
}
```

## A quiz

One question at a time, answered in short, often by voice. Say what was right, what was missing, and the one sentence that completes it. Then the next.

## At the end

Weak answers become lines in the lessons files (SKILL.md, "After the step"), and the topics to go on with a line in `roadmap.md`.
