-- The level helper from 0016 did not pin its search_path like every other function we create (checked by phase9.test.ts).
alter function app.level_for(integer) set search_path = public;
