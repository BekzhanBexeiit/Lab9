-- 17 қосымша студент (4-20 нөмірлер), әрқайсысы бір курсқа тіркелген; курстар кезекпен
-- N+1 мәселесін байқау үшін қолданылады (Step 5)
-- ЕСКЕРТУ: seed.sql-ден кейін бір рет қана іске қосу керек

INSERT INTO students (name, email)
SELECT 'Student ' || n, 'student' || n || '@example.com'
FROM generate_series(4, 20) AS n;

INSERT INTO enrollments (course_id, student_id)
SELECT (ARRAY['modern-frontend', 'backend-fastapi', 'databases-postgresql',
              'api-design', 'web-security', 'ai-integration'])[1 + (s.id % 6)], s.id
FROM students s
WHERE s.id > 3;
