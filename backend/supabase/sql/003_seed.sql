insert into public.status_options (key, label, color)
values
  ('alive', 'Alive', 'green'),
  ('dead', 'Dead', 'red'),
  ('enrolled', 'Enrolled', 'blue')
on conflict (key) do nothing;
