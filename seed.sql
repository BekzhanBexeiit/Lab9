-- seed.sql: бастапқы деректер (курстар data.py-дан алынған, Labs 4 және 5)
-- Файлды қайта іске қосуға болады: алдымен кестелерді тазалайды (users қосылды).
-- Тек оқыту деректер қорына арналған! Пайдаланушыларды seed_users.py жасайды.
TRUNCATE users, enrollments, students, courses RESTART IDENTITY;

INSERT INTO courses (id, title, description, credits, is_elective, likes, level) VALUES
  ('modern-frontend',     'Modern Frontend: React & Next.js',  'Build modern UIs with React and Next.js', 5, false, 24, 'intermediate'),
  ('backend-fastapi',     'Backend Foundations: FastAPI',       'REST APIs with FastAPI and SQLAlchemy',   5, false, 18, 'intermediate'),
  ('databases-postgresql','Databases: PostgreSQL',              'Relational databases and SQL mastery',    4, false, 15, 'beginner'),
  ('api-design',          'API Design: REST vs GraphQL',        'Compare REST and GraphQL in practice',    3, true,  11, 'advanced'),
  ('web-security',        'Web Security Essentials',            'OWASP Top 10 and secure coding',          3, true,   8, 'advanced'),
  ('ai-integration',      'AI/LLM Integration',                 'Integrate LLMs into web applications',    5, true,  32, 'beginner');

INSERT INTO students (name, email) VALUES
  ('Aigerim Sadykova', 'aigerim@example.com'),
  ('Daniyar Bekov',    'daniyar@example.com'),
  ('Asel Omarova',     'asel@example.com');

INSERT INTO enrollments (course_id, student_id) VALUES
  ('modern-frontend',  1),
  ('ai-integration',   1),
  ('backend-fastapi',  2),
  ('api-design',       2),
  ('databases-postgresql', 3),
  ('modern-frontend',  3);
