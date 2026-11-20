-- Кестелерді тазалап, бастапқы деректерді жүктейді
-- Пайдалану: psql -h localhost -U catalog_app -d course_catalog -v ON_ERROR_STOP=1 -f seed.sql

TRUNCATE TABLE enrollments, students, courses RESTART IDENTITY CASCADE;

INSERT INTO courses (id, title, description, credits, is_elective, likes, level) VALUES
  ('modern-frontend',    'Modern Frontend: React & Next.js',  'Build modern UIs with React and Next.js', 5, false, 24, 'intermediate'),
  ('backend-fastapi',    'Backend Foundations: FastAPI',       'REST APIs with FastAPI and SQLAlchemy',   5, false, 18, 'intermediate'),
  ('databases-postgresql','Databases: PostgreSQL',             'Relational databases and SQL mastery',    4, false, 15, 'beginner'),
  ('api-design',         'API Design: REST vs GraphQL',        'Compare REST and GraphQL in practice',    3, true,  11, 'advanced'),
  ('web-security',       'Web Security Essentials',            'OWASP Top 10 and secure coding',          3, true,   8, 'advanced'),
  ('ai-integration',     'AI/LLM Integration',                 'Integrate LLMs into web applications',    5, true,  32, 'beginner');

INSERT INTO students (name, email) VALUES
  ('Aigerim Bekova',  'aigerim@example.com'),
  ('Bekzhan Bexeiit', 'bekzhan@example.com'),
  ('Madina Nurova',   'madina@example.com');

INSERT INTO enrollments (course_id, student_id) VALUES
  ('modern-frontend',  1),
  ('ai-integration',   1),
  ('modern-frontend',  2),
  ('backend-fastapi',  2),
  ('ai-integration',   2),
  ('ai-integration',   3);
