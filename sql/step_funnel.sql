-- Applicants reaching each step, and how many of them moved on.
SELECT
    step_index,
    step,
    COUNT(*)                         AS reached,
    SUM(completed_step)              AS moved_on,
    COUNT(*) - SUM(completed_step)   AS dropped
FROM events
GROUP BY step_index, step
ORDER BY step_index;
