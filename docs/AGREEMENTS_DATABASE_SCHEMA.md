# Agreements & Proposals Database Schema (Supabase)

## Overview
This document defines the Supabase database schema for the Agreements & Proposals module, including tables for agreements, proposals, credit transactions, and document management.

---

## Tables

### 1. `agreements`

Stores all agreement submissions from users.

```sql
CREATE TABLE agreements (
    id UUID PRIMARY KEY DEFAULT gen_random_uuid(),
    agreement_number TEXT UNIQUE NOT NULL,
    user_email TEXT NOT NULL,
    
    -- Company Information
    company_name TEXT NOT NULL,
    gstin TEXT,
    pan_number TEXT,
    registered_address TEXT NOT NULL,
    contact_person TEXT NOT NULL,
    contact_email TEXT NOT NULL,
    contact_mobile TEXT NOT NULL,
    
    -- Verification Checklist
    gstin_verified BOOLEAN DEFAULT false,
    identity_verified BOOLEAN DEFAULT false,
    authorized_signatory_name TEXT,
    signature_uploaded BOOLEAN DEFAULT false,
    signature_url TEXT,
    signature_valid_declaration BOOLEAN DEFAULT false,
    terms_accepted BOOLEAN DEFAULT false,
    privacy_policy_accepted BOOLEAN DEFAULT false,
    
    -- Credit Request
    requested_credits INTEGER NOT NULL,
    approved_credits INTEGER DEFAULT 0,
    purpose TEXT,
    
    -- Status & Workflow
    status TEXT NOT NULL DEFAULT 'Pending Review',
    -- Status values: Pending Review, Under Review, Approved, Rejected, Needs Changes
    
    -- Admin Review
    reviewed_by TEXT,
    reviewed_at TIMESTAMPTZ,
    rejection_reason TEXT,
    admin_remarks TEXT,
    
    -- Credit Management
    credit_expiry_date DATE,
    credits_consumed INTEGER DEFAULT 0,
    credits_remaining INTEGER DEFAULT 0,
    
    -- Timestamps
    created_at TIMESTAMPTZ NOT NULL DEFAULT now(),
    updated_at TIMESTAMPTZ NOT NULL DEFAULT now(),
    
    -- Indexes
    CONSTRAINT agreements_user_email_fkey FOREIGN KEY (user_email) REFERENCES registered_users(email) ON DELETE CASCADE
);

CREATE INDEX idx_agreements_user_email ON agreements(user_email);
CREATE INDEX idx_agreements_status ON agreements(status);
CREATE INDEX idx_agreements_created_at ON agreements(created_at DESC);
CREATE INDEX idx_agreements_agreement_number ON agreements(agreement_number);
```

---

### 2. `proposals`

Auto-generated proposals when agreements are approved.

```sql
CREATE TABLE proposals (
    id UUID PRIMARY KEY DEFAULT gen_random_uuid(),
    proposal_number TEXT UNIQUE NOT NULL,
    agreement_id UUID NOT NULL,
    agreement_number TEXT NOT NULL,
    
    user_email TEXT NOT NULL,
    company_name TEXT NOT NULL,
    
    -- Credit Details
    requested_credits INTEGER NOT NULL,
    approved_credits INTEGER NOT NULL,
    credit_expiry_date DATE NOT NULL,
    
    -- Proposal Status
    status TEXT NOT NULL DEFAULT 'Generated',
    -- Status values: Generated, Sent, Viewed, Accepted, Expired
    
    -- Timestamps
    proposal_date TIMESTAMPTZ NOT NULL DEFAULT now(),
    approval_date TIMESTAMPTZ,
    created_at TIMESTAMPTZ NOT NULL DEFAULT now(),
    updated_at TIMESTAMPTZ NOT NULL DEFAULT now(),
    
    -- Foreign Keys
    CONSTRAINT proposals_agreement_id_fkey FOREIGN KEY (agreement_id) REFERENCES agreements(id) ON DELETE CASCADE,
    CONSTRAINT proposals_user_email_fkey FOREIGN KEY (user_email) REFERENCES registered_users(email) ON DELETE CASCADE
);

CREATE INDEX idx_proposals_user_email ON proposals(user_email);
CREATE INDEX idx_proposals_agreement_id ON proposals(agreement_id);
CREATE INDEX idx_proposals_proposal_number ON proposals(proposal_number);
CREATE INDEX idx_proposals_status ON proposals(status);
CREATE INDEX idx_proposals_created_at ON proposals(created_at DESC);
```

---

### 3. `credit_allocations`

Tracks all credit allocation operations (grant, reduce, extend, expire).

```sql
CREATE TABLE credit_allocations (
    id UUID PRIMARY KEY DEFAULT gen_random_uuid(),
    
    user_email TEXT NOT NULL,
    agreement_id UUID,
    proposal_id UUID,
    
    -- Transaction Details
    operation_type TEXT NOT NULL,
    -- Values: grant, reduce, extend_expiry, expire, consume, refund
    
    credits_before INTEGER NOT NULL DEFAULT 0,
    credits_change INTEGER NOT NULL,
    credits_after INTEGER NOT NULL DEFAULT 0,
    
    -- Metadata
    performed_by TEXT NOT NULL,
    reason TEXT,
    remarks TEXT,
    
    -- Related to requests (when consuming credits)
    request_id TEXT,
    
    -- Expiry Management
    expiry_date_before DATE,
    expiry_date_after DATE,
    
    -- Timestamps
    created_at TIMESTAMPTZ NOT NULL DEFAULT now(),
    
    -- Foreign Keys
    CONSTRAINT credit_allocations_user_email_fkey FOREIGN KEY (user_email) REFERENCES registered_users(email) ON DELETE CASCADE,
    CONSTRAINT credit_allocations_agreement_id_fkey FOREIGN KEY (agreement_id) REFERENCES agreements(id) ON DELETE SET NULL,
    CONSTRAINT credit_allocations_proposal_id_fkey FOREIGN KEY (proposal_id) REFERENCES proposals(id) ON DELETE SET NULL
);

CREATE INDEX idx_credit_allocations_user_email ON credit_allocations(user_email);
CREATE INDEX idx_credit_allocations_agreement_id ON credit_allocations(agreement_id);
CREATE INDEX idx_credit_allocations_created_at ON credit_allocations(created_at DESC);
CREATE INDEX idx_credit_allocations_operation_type ON credit_allocations(operation_type);
```

---

### 4. `agreement_documents`

Stores uploaded documents related to agreements (signatures, certificates, etc.).

```sql
CREATE TABLE agreement_documents (
    id UUID PRIMARY KEY DEFAULT gen_random_uuid(),
    agreement_id UUID NOT NULL,
    
    document_type TEXT NOT NULL,
    -- Values: signature, gstin_certificate, pan_card, authorization_letter, other
    
    document_name TEXT NOT NULL,
    document_url TEXT NOT NULL,
    file_size INTEGER,
    mime_type TEXT,
    
    uploaded_by TEXT NOT NULL,
    uploaded_at TIMESTAMPTZ NOT NULL DEFAULT now(),
    
    -- Foreign Keys
    CONSTRAINT agreement_documents_agreement_id_fkey FOREIGN KEY (agreement_id) REFERENCES agreements(id) ON DELETE CASCADE
);

CREATE INDEX idx_agreement_documents_agreement_id ON agreement_documents(agreement_id);
CREATE INDEX idx_agreement_documents_document_type ON agreement_documents(document_type);
```

---

### 5. `agreement_timeline`

Audit log for all agreement lifecycle events.

```sql
CREATE TABLE agreement_timeline (
    id UUID PRIMARY KEY DEFAULT gen_random_uuid(),
    agreement_id UUID NOT NULL,
    
    event_type TEXT NOT NULL,
    -- Values: submitted, under_review, approved, rejected, needs_changes, credits_granted, credits_consumed, credits_expired, document_uploaded
    
    event_description TEXT NOT NULL,
    performed_by TEXT NOT NULL,
    metadata JSONB,
    
    created_at TIMESTAMPTZ NOT NULL DEFAULT now(),
    
    -- Foreign Keys
    CONSTRAINT agreement_timeline_agreement_id_fkey FOREIGN KEY (agreement_id) REFERENCES agreements(id) ON DELETE CASCADE
);

CREATE INDEX idx_agreement_timeline_agreement_id ON agreement_timeline(agreement_id);
CREATE INDEX idx_agreement_timeline_created_at ON agreement_timeline(created_at DESC);
```

---

### 6. Update `registered_users` table

Add credit-related fields to the existing `registered_users` table:

```sql
ALTER TABLE registered_users
ADD COLUMN IF NOT EXISTS credit_balance INTEGER DEFAULT 0,
ADD COLUMN IF NOT EXISTS total_credits_granted INTEGER DEFAULT 0,
ADD COLUMN IF NOT EXISTS total_credits_consumed INTEGER DEFAULT 0,
ADD COLUMN IF NOT EXISTS current_credit_expiry_date DATE,
ADD COLUMN IF NOT EXISTS last_agreement_id UUID,
ADD COLUMN IF NOT EXISTS last_agreement_date TIMESTAMPTZ;
```

---

## Sequences

```sql
-- Agreement number sequence (AGR-YYYY-NNNN)
CREATE SEQUENCE IF NOT EXISTS agreement_number_seq START 1;

-- Proposal number sequence (PROP-YYYY-NNNN)
CREATE SEQUENCE IF NOT EXISTS proposal_number_seq START 1;
```

---

## Functions

### Auto-update timestamps

```sql
CREATE OR REPLACE FUNCTION update_updated_at_column()
RETURNS TRIGGER AS $$
BEGIN
    NEW.updated_at = now();
    RETURN NEW;
END;
$$ LANGUAGE plpgsql;

CREATE TRIGGER update_agreements_updated_at BEFORE UPDATE ON agreements
FOR EACH ROW EXECUTE FUNCTION update_updated_at_column();

CREATE TRIGGER update_proposals_updated_at BEFORE UPDATE ON proposals
FOR EACH ROW EXECUTE FUNCTION update_updated_at_column();
```

### Generate Agreement Number

```sql
CREATE OR REPLACE FUNCTION generate_agreement_number()
RETURNS TEXT AS $$
DECLARE
    year TEXT;
    seq_num TEXT;
BEGIN
    year := EXTRACT(YEAR FROM now())::TEXT;
    seq_num := LPAD(nextval('agreement_number_seq')::TEXT, 4, '0');
    RETURN 'AGR-' || year || '-' || seq_num;
END;
$$ LANGUAGE plpgsql;
```

### Generate Proposal Number

```sql
CREATE OR REPLACE FUNCTION generate_proposal_number()
RETURNS TEXT AS $$
DECLARE
    year TEXT;
    seq_num TEXT;
BEGIN
    year := EXTRACT(YEAR FROM now())::TEXT;
    seq_num := LPAD(nextval('proposal_number_seq')::TEXT, 4, '0');
    RETURN 'PROP-' || year || '-' || seq_num;
END;
$$ LANGUAGE plpgsql;
```

---

## Row Level Security (RLS)

```sql
-- Enable RLS
ALTER TABLE agreements ENABLE ROW LEVEL SECURITY;
ALTER TABLE proposals ENABLE ROW LEVEL SECURITY;
ALTER TABLE credit_allocations ENABLE ROW LEVEL SECURITY;
ALTER TABLE agreement_documents ENABLE ROW LEVEL SECURITY;
ALTER TABLE agreement_timeline ENABLE ROW LEVEL SECURITY;

-- Users can view their own agreements
CREATE POLICY "Users can view own agreements"
ON agreements FOR SELECT
USING (auth.email() = user_email);

-- Users can insert their own agreements
CREATE POLICY "Users can create own agreements"
ON agreements FOR INSERT
WITH CHECK (auth.email() = user_email);

-- Users can view their own proposals
CREATE POLICY "Users can view own proposals"
ON proposals FOR SELECT
USING (auth.email() = user_email);

-- Users can view their own credit allocations
CREATE POLICY "Users can view own credit allocations"
ON credit_allocations FOR SELECT
USING (auth.email() = user_email);

-- Admins can view all (using service role key in backend)
```

---

## Sample Data Flow

1. **User submits agreement** → Insert into `agreements` with status='Pending Review'
2. **Admin reviews** → Update `agreements`.status to 'Under Review'
3. **Admin approves** → 
   - Update `agreements`.status to 'Approved'
   - Insert into `proposals`
   - Insert into `credit_allocations` (operation_type='grant')
   - Update `registered_users`.credit_balance
   - Insert into `agreement_timeline`
4. **User generates report** →
   - Insert into `credit_allocations` (operation_type='consume')
   - Update `registered_users`.credit_balance
   - Update `agreements`.credits_consumed
5. **Credits expire** →
   - Insert into `credit_allocations` (operation_type='expire')
   - Update `registered_users`.credit_balance to 0

---

## Migration Script

Run this in Supabase SQL Editor to create all tables:

```sql
-- Run the CREATE TABLE statements above in order
-- Then run the CREATE INDEX statements
-- Then run the ALTER TABLE for registered_users
-- Then create sequences and functions
-- Finally enable RLS policies
```

---

## Notes

- All timestamps are stored in UTC with timezone (TIMESTAMPTZ)
- UUIDs are used as primary keys for better scalability
- Foreign keys ensure referential integrity
- Indexes optimize common queries (user lookups, status filters, date ranges)
- RLS policies ensure users can only access their own data
- Admin operations use service role key to bypass RLS
