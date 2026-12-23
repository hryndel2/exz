-- 3.19. Сохраняем подразделения, в том числе не имеющие открытых заявок.
SELECT d.id, d.title, COUNT(t.id) AS open_count
FROM departments AS d
LEFT JOIN tickets AS t ON t.dept = d.id AND t.state = 'open'
GROUP BY d.id, d.title
ORDER BY d.id;
