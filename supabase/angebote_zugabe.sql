-- MetzgerPost – Gratis-Zugabe bei Angeboten (17.12.2026, rein additiv)
-- Statt Streichpreis kann ein Angebot eine Zugabe haben: kleiner Kreis „gratis dazu / 500 g Zaziki“
-- und ein Satz unter dem Produktnamen („Pro kg gibt es 500 g Zaziki gratis dazu!“).
-- Bestehende Angebote bleiben unverändert (beide Spalten leer).
alter table public.angebote add column if not exists zugabe      text;  -- kurz, für den Kreis
alter table public.angebote add column if not exists zugabe_satz text;  -- Satz unter dem Namen (leer = keiner)
-- Rückweg: alter table public.angebote drop column if exists zugabe_satz, drop column if exists zugabe;
