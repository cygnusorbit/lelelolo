-- The admin can choose an icon for a category. It is an Ionicons name (the icon set both apps use); empty = the apps guess from the category name.
alter table categories add column icon text check (icon is null or icon ~ '^[a-z0-9-]{2,40}$');
grant select (icon) on categories to anon, authenticated;
