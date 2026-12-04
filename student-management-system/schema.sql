-- Student Management System
-- Run this entire script in Supabase -> SQL Editor -> New query.

create extension if not exists pgcrypto;

-- Keep updated_at current whenever a row is modified.
create or replace function public.set_updated_at()
returns trigger
language plpgsql
as $$
begin
  new.updated_at = now();
  return new;
end;
$$;

create table if not exists public.students (
  id uuid primary key default gen_random_uuid(),
  first_name text not null,
  last_name text not null,
  email text not null unique,
  date_of_birth date,
  enrollment_date date not null default current_date,
  status text not null default 'Active'
    check (status in ('Active', 'Inactive', 'Graduated')),
  updated_at timestamptz not null default now()
);

create table if not exists public.courses (
  id uuid primary key default gen_random_uuid(),
  course_code text not null unique,
  course_name text not null,
  credits integer check (credits is null or credits >= 0),
  updated_at timestamptz not null default now()
);

create table if not exists public.enrollments (
  id uuid primary key default gen_random_uuid(),
  student_id uuid not null references public.students(id) on delete cascade,
  course_id uuid not null references public.courses(id) on delete cascade,
  grade text,
  enrolled_at timestamptz not null default now(),
  updated_at timestamptz not null default now(),
  constraint enrollments_student_course_unique unique (student_id, course_id)
);

-- Re-create triggers safely if this script is run more than once.
drop trigger if exists students_set_updated_at on public.students;
create trigger students_set_updated_at
before update on public.students
for each row execute function public.set_updated_at();

drop trigger if exists courses_set_updated_at on public.courses;
create trigger courses_set_updated_at
before update on public.courses
for each row execute function public.set_updated_at();

drop trigger if exists enrollments_set_updated_at on public.enrollments;
create trigger enrollments_set_updated_at
before update on public.enrollments
for each row execute function public.set_updated_at();

-- Enable Row Level Security on every application table.
alter table public.students enable row level security;
alter table public.courses enable row level security;
alter table public.enrollments enable row level security;

-- This is an internal admin MVP: any authenticated Supabase user can manage
-- records. Do not create public sign-ups; add administrator accounts manually.
drop policy if exists "Authenticated users can manage students" on public.students;
create policy "Authenticated users can manage students"
on public.students
for all to authenticated
using (true)
with check (true);

drop policy if exists "Authenticated users can manage courses" on public.courses;
create policy "Authenticated users can manage courses"
on public.courses
for all to authenticated
using (true)
with check (true);

drop policy if exists "Authenticated users can manage enrollments" on public.enrollments;
create policy "Authenticated users can manage enrollments"
on public.enrollments
for all to authenticated
using (true)
with check (true);

-- Helpful indexes for the common list and relationship queries.
create index if not exists idx_students_last_name on public.students (last_name);
create index if not exists idx_enrollments_student_id on public.enrollments (student_id);
create index if not exists idx_enrollments_course_id on public.enrollments (course_id);
create index if not exists idx_enrollments_enrolled_at on public.enrollments (enrolled_at desc);
