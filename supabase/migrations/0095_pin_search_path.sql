-- 0095: pin search_path on the five functions that had none (found by the phase9 test).
-- Safe and reversible: only a setting on each function changes, not what it does.
alter function app.guard_avatar() set search_path = public;
alter function app.guard_category_icon() set search_path = public;
alter function app.guard_offer_photo() set search_path = public;
alter function app.guard_promo_picture() set search_path = public;
alter function app.translation_limit(text, text) set search_path = public;
