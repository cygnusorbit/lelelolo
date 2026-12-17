-- 0041 left app.valid_web_colours without a pinned search_path (every function we create must pin one; phase9 test checks this).
alter function app.valid_web_colours(jsonb) set search_path = pg_catalog, public;
