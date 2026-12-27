"""Accept today's purchase date in every time zone.

The application refuses future dates in the time zone of the installation. This rule is the
safety net below it, so it now uses the latest local date on Earth, UTC+14, instead of Paris.
Everything else in the function is unchanged from 0002_integrity.
"""

from django.db import migrations

ORDER_GUARD = r"""
CREATE OR REPLACE FUNCTION public.reserve_m7_order_guard() RETURNS trigger LANGUAGE plpgsql SET search_path=pg_catalog AS $$
DECLARE s public.catalog_supplier%ROWTYPE;
BEGIN
 IF TG_OP='DELETE' THEN RAISE EXCEPTION 'Purchase history cannot be deleted' USING ERRCODE='23514'; END IF;
 IF TG_OP='UPDATE' THEN
  IF (to_jsonb(NEW)-ARRAY['status','version']) IS DISTINCT FROM (to_jsonb(OLD)-ARRAY['status','version']) THEN RAISE EXCEPTION 'Initial purchase is immutable' USING ERRCODE='23514'; END IF;
 ELSE
  SELECT * INTO s FROM public.catalog_supplier WHERE id=NEW.supplier_id FOR UPDATE;
  IF NEW.supplier_code<>s.code OR NEW.supplier_name<>s.name OR NEW.supplier_website<>s.website
  OR NEW.reference_key<>normalize(btrim(NEW.external_reference,' '),NFC)
  OR NEW.reference!~'^ACH-[0-9]{8,}$' OR NEW.purchased_on>(CURRENT_TIMESTAMP AT TIME ZONE 'UTC' + interval '14 hours')::date
  OR NOT EXISTS(SELECT 1 FROM public.core_operation o JOIN public.core_operationintent i ON i.id=o.intent_id JOIN public.accounts_user u ON u.id=o.actor_id WHERE o.id=NEW.creation_operation_id AND o.command_type='orders.create' AND o.resource_id IS NULL AND o.actor_role='ADMIN' AND i.state='READY' AND u.role='ADMIN' AND u.is_active AND NOT u.must_change_password AND NEW.author_name=u.display_name)
  THEN RAISE EXCEPTION 'Invalid purchase origin or snapshot' USING ERRCODE='23514'; END IF;
 END IF;
 RETURN NEW;
END; $$;
"""


class Migration(migrations.Migration):
    dependencies = [("purchasing", "0003_remove_orderline_order_line_m7_equation_and_more")]
    operations = [migrations.RunSQL(ORDER_GUARD, reverse_sql=migrations.RunSQL.noop)]
