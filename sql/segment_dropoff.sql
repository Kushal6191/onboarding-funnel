-- Drop-off at each step, split by device and by document readiness.
SELECT
    step_index,
    step,
    device,
    documents_ready,
    COUNT(*)                                        AS reached,
    COUNT(*) - SUM(completed_step)                  AS dropped,
    ROUND(1.0 * (COUNT(*) - SUM(completed_step)) / COUNT(*), 4) AS drop_rate
FROM events
WHERE step <> 'submitted'
GROUP BY step_index, step, device, documents_ready
ORDER BY step_index, device, documents_ready;
