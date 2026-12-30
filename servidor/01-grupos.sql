-- Ese eres tú · servidor, fase 1: personas, grupos y códigos.
-- Las tablas viven en el esquema privado "app", que la API no expone.
-- La app solo puede llamar a las funciones public.g_*, y cada una comprueba quién llama.

create schema if not exists app;
revoke all on schema app from public, anon, authenticated;

create table if not exists app.personas(
  id uuid primary key default gen_random_uuid(),
  uid uuid unique references auth.users(id) on delete set null,
  nombre text not null check (char_length(nombre) between 1 and 30),
  recu text not null unique,               -- huella del código de recuperación, nunca el código
  creada timestamptz not null default now()
);
create table if not exists app.grupos(
  id uuid primary key default gen_random_uuid(),
  nombre text not null check (char_length(nombre) between 1 and 40),
  codigo text not null unique,
  creado timestamptz not null default now()
);
create table if not exists app.miembros(
  id uuid primary key default gen_random_uuid(),
  grupo uuid not null references app.grupos(id) on delete cascade,
  persona uuid references app.personas(id) on delete set null,   -- null = invitado sin app
  nombre text not null check (char_length(nombre) between 1 and 30),
  admin boolean not null default false,
  activo boolean not null default true,
  alta timestamptz not null default now()
);
create unique index if not exists miembros_persona on app.miembros(grupo, persona) where persona is not null;
create unique index if not exists miembros_nombre on app.miembros(grupo, lower(nombre)) where activo;
create index if not exists miembros_de on app.miembros(persona);

alter table app.personas enable row level security;
alter table app.grupos enable row level security;
alter table app.miembros enable row level security;

-- ---------- piezas internas ----------
create or replace function app.codigo(n int) returns text language plpgsql volatile set search_path='' as $$
declare a constant text := 'ABCDEFGHJKMNPQRSTUVWXYZ23456789'; b bytea; r text := ''; v int;
begin                                       -- 31 letras sin 0/O/1/I/L; se descarta lo que sesgaría
  while char_length(r) < n loop
    b := extensions.gen_random_bytes(32);
    for i in 0..31 loop
      v := get_byte(b, i);
      if v < 248 and char_length(r) < n then r := r || substr(a, v % 31 + 1, 1); end if;
    end loop;
  end loop;
  return r;
end $$;

create or replace function app.limpia(t text) returns text language sql immutable set search_path='' as
$$ select btrim(regexp_replace(regexp_replace(coalesce(t,''), '[[:cntrl:]<>]', '', 'g'), '\s+', ' ', 'g')) $$;

create or replace function app.norma(t text) returns text language sql immutable set search_path='' as
$$ select regexp_replace(upper(coalesce(t,'')), '[^A-Z0-9]', '', 'g') $$;

create or replace function app.huella(t text) returns text language sql immutable set search_path='' as
$$ select encode(extensions.digest(app.norma(t), 'sha256'), 'hex') $$;

create or replace function app.yo() returns uuid language plpgsql stable set search_path='' as $$
declare p uuid;
begin
  if auth.uid() is null then raise exception 'Tienes que entrar primero'; end if;
  select id into p from app.personas where uid = auth.uid();
  return p;
end $$;

create or replace function app.nombre_ok(t text, m int) returns text language plpgsql immutable set search_path='' as $$
declare n text := app.limpia(t);
begin
  if char_length(n) < 1 then raise exception 'Falta el nombre'; end if;
  if char_length(n) > m then raise exception 'El nombre es demasiado largo (máximo % letras)', m; end if;
  return n;
end $$;

-- devuelve la persona que llama; si es nueva, la crea junto con su código de recuperación
create or replace function app.alta(p_nombre text, out persona uuid, out recu text) language plpgsql set search_path='' as $$
begin
  persona := app.yo();
  if persona is null then
    recu := app.codigo(16);
    insert into app.personas(uid, nombre, recu) values (auth.uid(), app.nombre_ok(p_nombre, 30), app.huella(recu)) returning id into persona;
  end if;
end $$;

create or replace function app.soy(p_grupo uuid, p_admin boolean default false) returns uuid language plpgsql stable set search_path='' as $$
declare m app.miembros;
begin
  select * into m from app.miembros where grupo = p_grupo and persona = app.yo() and activo;
  if m.id is null then raise exception 'No estás en ese grupo'; end if;
  if p_admin and not m.admin then raise exception 'Solo puede hacerlo quien administra el grupo'; end if;
  return m.id;
end $$;

-- ---------- lo que puede llamar la app ----------
create or replace function public.g_mios() returns jsonb language sql stable security definer set search_path='' as $$
  select coalesce(jsonb_agg(jsonb_build_object(
    'id', g.id, 'nombre', g.nombre, 'codigo', g.codigo, 'yo', m.id, 'admin', m.admin,
    'miembros', (select jsonb_agg(jsonb_build_object('id', x.id, 'nombre', x.nombre, 'admin', x.admin, 'invitado', x.persona is null) order by x.alta, x.id)
                 from app.miembros x where x.grupo = g.id and x.activo)) order by m.alta), '[]'::jsonb)
  from app.miembros m join app.grupos g on g.id = m.grupo
  where m.persona = app.yo() and m.activo
$$;

create or replace function public.g_crear(p_grupo text, p_nombre text) returns jsonb language plpgsql security definer set search_path='' as $$
declare a record; g uuid; n text := app.nombre_ok(p_nombre, 30); ng text := app.nombre_ok(p_grupo, 40);
begin
  select * into a from app.alta(n);
  if (select count(*) from app.miembros where persona = a.persona and activo) >= 10 then raise exception 'Puedes estar en 10 grupos como máximo'; end if;
  insert into app.grupos(nombre, codigo) values (ng, app.codigo(8)) returning id into g;
  insert into app.miembros(grupo, persona, nombre, admin) values (g, a.persona, n, true);
  return jsonb_build_object('grupo', g, 'recu', a.recu);
end $$;

drop function if exists public.g_unirse(text, text);
create or replace function public.g_unirse(p_codigo text, p_nombre text, p_reclama boolean default false) returns jsonb language plpgsql security definer set search_path='' as $$
declare a record; g uuid; n text := app.nombre_ok(p_nombre, 30); m app.miembros; o app.miembros;
begin
  if auth.uid() is null then raise exception 'Tienes que entrar primero'; end if;
  select id into g from app.grupos where codigo = app.norma(p_codigo) for update;
  if g is null then raise exception 'Ese código no existe. Revísalo con quien te lo pasó'; end if;
  select * into a from app.alta(n);
  select * into m from app.miembros where grupo = g and persona = a.persona;
  if m.activo then return jsonb_build_object('grupo', g, 'recu', a.recu); end if;
  if (select count(*) from app.miembros where persona = a.persona and activo) >= 10 then raise exception 'Puedes estar en 10 grupos como máximo'; end if;
  select * into o from app.miembros where grupo = g and activo and lower(nombre) = lower(n);
  if o.id is not null then
    if o.persona is null and m.id is null then      -- es un invitado sin app: puede ser la misma persona
      if not p_reclama then raise exception 'Ya hay un invitado que se llama %', o.nombre using hint = 'invitado'; end if;
      update app.miembros set persona = a.persona where id = o.id;
      return jsonb_build_object('grupo', g, 'recu', a.recu);
    end if;
    raise exception 'Ya hay alguien que se llama % en el grupo. Añade tu apellido o una inicial', n;
  end if;
  if (select count(*) from app.miembros where grupo = g and activo) >= 100 then raise exception 'El grupo está lleno'; end if;
  if m.id is not null then update app.miembros set activo = true, nombre = n, admin = false where id = m.id;
  else insert into app.miembros(grupo, persona, nombre) values (g, a.persona, n); end if;
  return jsonb_build_object('grupo', g, 'recu', a.recu);
end $$;


create or replace function public.g_recuperar(p_codigo text) returns void language plpgsql security definer set search_path='' as $$
declare p uuid; actual uuid := app.yo();
begin
  select id into p from app.personas where recu = app.huella(p_codigo) for update;
  if p is null then raise exception 'Ese código de recuperación no existe'; end if;
  if p = actual then return; end if;
  if actual is not null then
    if exists(select 1 from app.miembros where persona = actual and activo) then
      raise exception 'En este móvil ya tienes otra identidad con grupos. Bórrala antes de recuperar la otra'; end if;
    delete from app.personas where id = actual;
  end if;
  update app.personas set uid = auth.uid() where id = p;
end $$;

create or replace function public.g_nueva_recu() returns text language plpgsql security definer set search_path='' as $$
declare p uuid := app.yo(); c text := app.codigo(16);
begin
  if p is null then raise exception 'Todavía no estás en ningún grupo'; end if;
  update app.personas set recu = app.huella(c) where id = p;
  return c;
end $$;

create or replace function public.g_invitado(p_grupo uuid, p_nombre text) returns uuid language plpgsql security definer set search_path='' as $$
declare n text := app.nombre_ok(p_nombre, 30); r uuid;
begin
  perform app.soy(p_grupo);
  perform 1 from app.grupos where id = p_grupo for update;
  if exists(select 1 from app.miembros where grupo = p_grupo and activo and lower(nombre) = lower(n)) then raise exception 'Ya hay alguien que se llama % en el grupo', n; end if;
  if (select count(*) from app.miembros where grupo = p_grupo and activo) >= 100 then raise exception 'El grupo está lleno'; end if;
  insert into app.miembros(grupo, nombre) values (p_grupo, n) returning id into r;
  return r;
end $$;

create or replace function public.g_quitar(p_miembro uuid) returns void language plpgsql security definer set search_path='' as $$
declare m app.miembros; y uuid;
begin
  select * into m from app.miembros where id = p_miembro and activo;
  if m.id is null then raise exception 'Esa persona ya no está en el grupo'; end if;
  y := app.soy(m.grupo, true);
  if y = m.id then raise exception 'Para irte tú, usa «Salir del grupo»'; end if;
  update app.miembros set activo = false, admin = false where id = m.id;
end $$;

create or replace function public.g_nuevo_codigo(p_grupo uuid) returns text language plpgsql security definer set search_path='' as $$
declare c text := app.codigo(8);
begin
  perform app.soy(p_grupo, true);
  update app.grupos set codigo = c where id = p_grupo;
  return c;
end $$;

-- si se va quien administra, hereda la persona con app más antigua; sin nadie con app, el grupo se borra
create or replace function app.hereda(p_grupo uuid) returns void language plpgsql set search_path='' as $$
begin
  if not exists(select 1 from app.miembros where grupo = p_grupo and activo and persona is not null) then
    delete from app.grupos where id = p_grupo;
  elsif not exists(select 1 from app.miembros where grupo = p_grupo and activo and admin) then
    update app.miembros set admin = true where id = (select id from app.miembros where grupo = p_grupo and activo and persona is not null order by alta, id limit 1);
  end if;
end $$;

create or replace function public.g_salir(p_grupo uuid) returns void language plpgsql security definer set search_path='' as $$
declare y uuid := app.soy(p_grupo);
begin
  perform 1 from app.grupos where id = p_grupo for update;
  update app.miembros set activo = false, admin = false where id = y;
  perform app.hereda(p_grupo);
end $$;

-- borra la identidad del servidor. En los grupos queda una ficha sin nombre real
create or replace function public.g_borrarme() returns void language plpgsql security definer set search_path='' as $$
declare p uuid := app.yo(); gs uuid[]; g uuid;
begin
  if p is not null then
    select array_agg(grupo) into gs from app.miembros where persona = p;
    update app.miembros set activo = false, admin = false, persona = null, nombre = 'Jugador borrado' where persona = p;
    delete from app.personas where id = p;
    foreach g in array coalesce(gs, '{}') loop perform app.hereda(g); end loop;
  end if;
  delete from auth.users where id = auth.uid();
end $$;

-- ---------- permisos ----------
revoke all on all tables in schema app from public, anon, authenticated;
revoke all on all functions in schema app from public, anon, authenticated;
do $$ declare f record; begin
  for f in select p.oid::regprocedure s from pg_proc p join pg_namespace n on n.oid = p.pronamespace where n.nspname = 'public' and p.proname like 'g\_%' loop
    execute format('revoke all on function %s from public, anon', f.s);
    execute format('grant execute on function %s to authenticated', f.s);
  end loop;
end $$;
notify pgrst, 'reload schema';
