# Practice: the shapes of a coding task

Read by a practice session (/cenk-jobs:practice) before its first task. Java with Maven and JUnit 5; another
language when the person names one.

## Two classes, in the test folder

- Both in the folder `practice.py where <job>` prints, `src/test/java/<package as folders>/`, never in `src/main`.
  Example: `io/github/janedoe/practice/acme/MergeIntervals.java` and `MergeIntervalsTest.java`.
- The task class: the task, one example and the time target in its Javadoc; one public method `solve` that returns
  `null` or `0`, with `// TODO`. Never a line of the solution.
- The test class: JUnit 5; one instance of the task class; one `@Test` per example and per edge case (empty, a
  single item, unsorted input, the input left unchanged); `assertEquals` or `assertArrayEquals`. Every test also
  checks the result, so none passes on the empty task class.

## Example (made up)

```java
package io.github.janedoe.practice.acme;

/**
 * Merge every pair of overlapping intervals and return them sorted by start.
 * Example: [[1,3],[2,6],[8,10]] -> [[1,6],[8,10]]. Target: 20 minutes, O(n log n).
 */
public class MergeIntervals {
    public int[][] solve(int[][] intervals) {
        // TODO
        return null;
    }
}
```

```java
package io.github.janedoe.practice.acme;

import static org.junit.jupiter.api.Assertions.assertArrayEquals;

import org.junit.jupiter.api.Test;

class MergeIntervalsTest {
    private final MergeIntervals task = new MergeIntervals();

    @Test
    void mergesOverlapping() {
        assertArrayEquals(new int[][] {{1, 6}, {8, 10}}, task.solve(new int[][] {{1, 3}, {2, 6}, {8, 10}}));
    }

    @Test
    void emptyStaysEmpty() {
        assertArrayEquals(new int[0][], task.solve(new int[0][]));
    }

    @Test
    void singleStaysSingle() {
        assertArrayEquals(new int[][] {{4, 5}}, task.solve(new int[][] {{4, 5}}));
    }

    @Test
    void unsortedInputIsSortedAndNotChanged() {
        int[][] given = {{8, 10}, {1, 3}};
        assertArrayEquals(new int[][] {{1, 3}, {8, 10}}, task.solve(given));
        assertArrayEquals(new int[][] {{8, 10}, {1, 3}}, given);
    }
}
```

## The review, after the person's solution

- Run `mvn -q test -Dtest=<Class>Test` in the project folder; a failing test is read to the person by its name.
- Then four lines: correctness (the cases that fail), its O() in time and space, a simpler standard approach when
  one exists, naming. Example: "Passes 5 of 6: fails on a single interval. O(n log n) time, O(n) space. Sorting by
  start then one pass is the standard approach: yours. `tmp` -> `merged`."
