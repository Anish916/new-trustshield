-- Migration: Add missing columns to bulk_request_companies
-- Run this in your Supabase SQL Editor or PostgreSQL client

ALTER TABLE public.bulk_request_companies
  ADD COLUMN IF NOT EXISTS legal_entity  TEXT DEFAULT '',
  ADD COLUMN IF NOT EXISTS state         TEXT DEFAULT '',
  ADD COLUMN IF NOT EXISTS city          TEXT DEFAULT '',
  ADD COLUMN IF NOT EXISTS pincode       TEXT DEFAULT '',
  ADD COLUMN IF NOT EXISTS photo_option  TEXT DEFAULT '';
