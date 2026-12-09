-- Fresh-install schema for Valient Laundry.
-- Run in the Supabase SQL Editor before using the backend.

CREATE EXTENSION IF NOT EXISTS "uuid-ossp";


-- Admin and courier profiles are linked to Supabase Auth accounts.

CREATE TABLE public.users (
    user_id UUID PRIMARY KEY DEFAULT uuid_generate_v4(),
    auth_user_id UUID NOT NULL UNIQUE REFERENCES auth.users(id) ON DELETE CASCADE,
    name VARCHAR(255) NOT NULL,
    phone_number VARCHAR(50) NOT NULL UNIQUE,
    role VARCHAR(20) NOT NULL CHECK (role IN ('Admin', 'Courier')),
    created_at TIMESTAMPTZ NOT NULL DEFAULT CURRENT_TIMESTAMP
);


-- Customer details are stored on orders; customers do not need accounts.

CREATE TABLE public.orders (
    order_id UUID PRIMARY KEY DEFAULT uuid_generate_v4(),
    order_code VARCHAR(20) NOT NULL UNIQUE,
    customer_name VARCHAR(255) NOT NULL,
    customer_phone VARCHAR(50) NOT NULL,
    whatsapp_opt_in BOOLEAN NOT NULL DEFAULT FALSE,
    address TEXT NOT NULL,
    zone_area VARCHAR(100) NOT NULL,
    pickup_method VARCHAR(30) NOT NULL
        CHECK (pickup_method IN ('COURIER_PICKUP', 'CUSTOMER_DROPOFF')),
    return_method VARCHAR(30) NOT NULL
        CHECK (return_method IN ('COURIER_DELIVERY', 'CUSTOMER_PICKUP')),
    service_type VARCHAR(20) NOT NULL
        CHECK (service_type IN ('Express', 'Regular', 'Next Day')),
    received_at TIMESTAMPTZ,
    service_deadline TIMESTAMPTZ,
    delivery_eligible_at TIMESTAMPTZ,
    weight_kg NUMERIC(4, 2) NOT NULL DEFAULT 0.00,
    total_price NUMERIC(10, 2) NOT NULL DEFAULT 0.00,
    payment_status VARCHAR(50) NOT NULL DEFAULT 'PAID - CASH',
    package_details VARCHAR(255) NOT NULL DEFAULT '1 sealed bag',
    status VARCHAR(40) NOT NULL DEFAULT 'Awaiting pickup'
        CHECK (
            status IN (
                'Awaiting pickup',
                'Awaiting drop-off',
                'On the way to pickup',
                'Picked up',
                'At branch',
                'Processing',
                'Ready for delivery',
                'On the way to customer',
                'Delivered',
                'Cancelled'
            )
        ),
    created_at TIMESTAMPTZ NOT NULL DEFAULT CURRENT_TIMESTAMP
);


-- Human-readable order codes.

CREATE SEQUENCE public.order_code_seq START WITH 249;

CREATE OR REPLACE FUNCTION public.generate_order_code()
RETURNS TRIGGER
LANGUAGE plpgsql
SECURITY DEFINER
SET search_path = ''
AS $$
BEGIN
    IF NEW.order_code IS NULL OR NEW.order_code = '' THEN
        NEW.order_code := 'VL-' || LPAD(NEXTVAL('public.order_code_seq')::TEXT, 4, '0');
    END IF;

    RETURN NEW;
END;
$$;

CREATE TRIGGER trigger_set_order_code
BEFORE INSERT ON public.orders
FOR EACH ROW
EXECUTE FUNCTION public.generate_order_code();


-- Tasks are created for courier pickup and/or return delivery.

CREATE TABLE public.courier_tasks (
    task_id UUID PRIMARY KEY DEFAULT uuid_generate_v4(),
    order_id UUID NOT NULL REFERENCES public.orders(order_id) ON DELETE CASCADE,
    courier_id UUID REFERENCES public.users(user_id) ON DELETE SET NULL,
    task_type VARCHAR(20) NOT NULL DEFAULT 'DELIVERY'
        CHECK (task_type IN ('PICKUP', 'DELIVERY')),
    status VARCHAR(20) NOT NULL DEFAULT 'PENDING'
        CHECK (status IN ('PENDING', 'COMPLETED', 'CANCELLED')),
    priority_rank INTEGER NOT NULL DEFAULT 999,
    shift_date DATE NOT NULL DEFAULT CURRENT_DATE,
    created_at TIMESTAMPTZ NOT NULL DEFAULT CURRENT_TIMESTAMP
);


-- Proof photos are stored in the private delivery-proofs Storage bucket.

CREATE TABLE public.delivery_proofs (
    proof_id UUID PRIMARY KEY DEFAULT uuid_generate_v4(),
    order_id UUID NOT NULL REFERENCES public.orders(order_id) ON DELETE CASCADE,
    task_id UUID REFERENCES public.courier_tasks(task_id) ON DELETE SET NULL,
    courier_id UUID REFERENCES public.users(user_id) ON DELETE SET NULL,
    proof_type VARCHAR(20) NOT NULL
        CHECK (proof_type IN ('PICKUP', 'DELIVERY')),
    photo_url TEXT NOT NULL,
    notes TEXT,
    created_at TIMESTAMPTZ NOT NULL DEFAULT CURRENT_TIMESTAMP
);


-- Look up the signed-in staff profile without exposing role data publicly.

CREATE OR REPLACE FUNCTION public.current_staff_id()
RETURNS UUID
LANGUAGE SQL
STABLE
SECURITY DEFINER
SET search_path = ''
AS $$
    SELECT u.user_id
    FROM public.users AS u
    WHERE u.auth_user_id = (SELECT auth.uid())
      AND u.role IN ('Admin', 'Courier')
    LIMIT 1
$$;

CREATE OR REPLACE FUNCTION public.current_staff_role()
RETURNS TEXT
LANGUAGE SQL
STABLE
SECURITY DEFINER
SET search_path = ''
AS $$
    SELECT u.role
    FROM public.users AS u
    WHERE u.auth_user_id = (SELECT auth.uid())
      AND u.role IN ('Admin', 'Courier')
    LIMIT 1
$$;

REVOKE ALL ON FUNCTION public.current_staff_id() FROM PUBLIC, anon;
REVOKE ALL ON FUNCTION public.current_staff_role() FROM PUBLIC, anon;
REVOKE ALL ON FUNCTION public.generate_order_code() FROM PUBLIC, anon, authenticated;
GRANT EXECUTE ON FUNCTION public.current_staff_id() TO authenticated;
GRANT EXECUTE ON FUNCTION public.current_staff_role() TO authenticated;


-- Create orders and their initial courier tasks atomically.

CREATE OR REPLACE FUNCTION public.create_dispatch_order(
    p_customer_name TEXT,
    p_customer_phone TEXT,
    p_address TEXT,
    p_zone_area TEXT,
    p_service_type TEXT,
    p_pickup_method TEXT,
    p_return_method TEXT,
    p_whatsapp_opt_in BOOLEAN,
    p_weight_kg NUMERIC DEFAULT 3.5,
    p_total_price NUMERIC DEFAULT 40000.0
)
RETURNS JSONB
LANGUAGE plpgsql
SECURITY DEFINER
SET search_path = ''
AS $$
DECLARE
    v_order public.orders%ROWTYPE;
    v_now TIMESTAMPTZ := clock_timestamp();
    v_local_now TIMESTAMP;
    v_shift_date DATE;
BEGIN
    IF public.current_staff_role() IS DISTINCT FROM 'Admin' THEN
        RAISE EXCEPTION 'Only admins can create orders.';
    END IF;

    IF p_service_type NOT IN ('Express', 'Regular', 'Next Day') THEN
        RAISE EXCEPTION 'Invalid laundry service.';
    END IF;
    IF p_pickup_method NOT IN ('COURIER_PICKUP', 'CUSTOMER_DROPOFF') THEN
        RAISE EXCEPTION 'Invalid pickup method.';
    END IF;
    IF p_return_method NOT IN ('COURIER_DELIVERY', 'CUSTOMER_PICKUP') THEN
        RAISE EXCEPTION 'Invalid return method.';
    END IF;

    v_local_now := v_now AT TIME ZONE 'Asia/Jakarta';
    IF p_service_type = 'Express' AND v_local_now::TIME > TIME '17:00' THEN
        RAISE EXCEPTION 'Express orders are accepted until 17:00 WIB.';
    END IF;

    INSERT INTO public.orders (
        customer_name,
        customer_phone,
        whatsapp_opt_in,
        address,
        zone_area,
        pickup_method,
        return_method,
        service_type,
        weight_kg,
        total_price,
        status
    )
    VALUES (
        p_customer_name,
        p_customer_phone,
        COALESCE(p_whatsapp_opt_in, FALSE),
        p_address,
        p_zone_area,
        p_pickup_method,
        p_return_method,
        p_service_type,
        p_weight_kg,
        p_total_price,
        CASE
            WHEN p_pickup_method = 'COURIER_PICKUP' THEN 'Awaiting pickup'
            ELSE 'Awaiting drop-off'
        END
    )
    RETURNING * INTO v_order;

    v_shift_date := v_local_now::DATE;
    IF p_pickup_method = 'COURIER_PICKUP' THEN
        INSERT INTO public.courier_tasks (order_id, task_type, shift_date, priority_rank)
        VALUES (v_order.order_id, 'PICKUP', v_shift_date, 1);
    END IF;

    IF p_return_method = 'COURIER_DELIVERY' THEN
        v_shift_date := CASE p_service_type
            WHEN 'Next Day' THEN v_local_now::DATE + 1
            WHEN 'Regular' THEN v_local_now::DATE + 2
            ELSE v_local_now::DATE
        END;

        INSERT INTO public.courier_tasks (order_id, task_type, shift_date, priority_rank)
        VALUES (
            v_order.order_id,
            'DELIVERY',
            v_shift_date,
            CASE p_service_type
                WHEN 'Express' THEN 1
                WHEN 'Next Day' THEN 2
                ELSE 3
            END
        );
    END IF;

    RETURN TO_JSONB(v_order);
END;
$$;


-- Start service deadlines when laundry reaches the outlet.

CREATE OR REPLACE FUNCTION public.mark_laundry_received(p_order_id UUID)
RETURNS JSONB
LANGUAGE plpgsql
SECURITY DEFINER
SET search_path = ''
AS $$
DECLARE
    v_order public.orders%ROWTYPE;
    v_received_at TIMESTAMPTZ := clock_timestamp();
    v_local_received TIMESTAMP;
    v_service_deadline TIMESTAMPTZ;
    v_delivery_eligible_at TIMESTAMPTZ;
    v_delivery_date DATE;
BEGIN
    IF public.current_staff_role() IS DISTINCT FROM 'Admin' THEN
        RAISE EXCEPTION 'Only admins can record outlet intake.';
    END IF;

    SELECT *
    INTO v_order
    FROM public.orders
    WHERE order_id = p_order_id
    FOR UPDATE;

    IF NOT FOUND THEN
        RAISE EXCEPTION 'Order not found.';
    END IF;
    IF v_order.received_at IS NOT NULL
       OR v_order.status NOT IN (
           'Awaiting pickup',
           'Awaiting drop-off',
           'Picked up',
           'At branch'
       ) THEN
        RAISE EXCEPTION 'Laundry has already been received.';
    END IF;

    v_local_received := v_received_at AT TIME ZONE 'Asia/Jakarta';
    v_service_deadline := CASE v_order.service_type
        WHEN 'Express' THEN v_received_at + INTERVAL '4 hours'
        WHEN 'Regular' THEN v_received_at + INTERVAL '2 days'
        ELSE NULL
    END;
    v_delivery_eligible_at := CASE
        WHEN v_order.service_type = 'Next Day' THEN
            ((v_local_received::DATE + 1) + TIME '18:00')
                AT TIME ZONE 'Asia/Jakarta'
        ELSE v_received_at
    END;
    v_delivery_date := CASE v_order.service_type
        WHEN 'Next Day' THEN v_local_received::DATE + 1
        WHEN 'Regular' THEN (v_service_deadline AT TIME ZONE 'Asia/Jakarta')::DATE
        ELSE v_local_received::DATE
    END;

    UPDATE public.orders
    SET received_at = v_received_at,
        service_deadline = v_service_deadline,
        delivery_eligible_at = v_delivery_eligible_at,
        status = 'Processing'
    WHERE order_id = p_order_id
    RETURNING * INTO v_order;

    UPDATE public.courier_tasks
    SET shift_date = v_delivery_date
    WHERE order_id = p_order_id
      AND task_type = 'DELIVERY'
      AND status = 'PENDING';

    RETURN TO_JSONB(v_order);
END;
$$;


CREATE OR REPLACE FUNCTION public.mark_order_ready(p_order_id UUID)
RETURNS JSONB
LANGUAGE plpgsql
SECURITY DEFINER
SET search_path = ''
AS $$
DECLARE
    v_order public.orders%ROWTYPE;
BEGIN
    IF public.current_staff_role() IS DISTINCT FROM 'Admin' THEN
        RAISE EXCEPTION 'Only admins can mark an order ready.';
    END IF;

    UPDATE public.orders
    SET status = 'Ready for delivery'
    WHERE order_id = p_order_id
      AND received_at IS NOT NULL
      AND status = 'Processing'
    RETURNING * INTO v_order;

    IF NOT FOUND THEN
        RAISE EXCEPTION 'Order is not being processed.';
    END IF;

    RETURN TO_JSONB(v_order);
END;
$$;


-- Update courier progress; collection and delivery require proof photos.

CREATE OR REPLACE FUNCTION public.update_order_progress(
    p_order_id UUID,
    p_task_id UUID,
    p_new_status TEXT,
    p_proof_path TEXT DEFAULT NULL,
    p_notes TEXT DEFAULT NULL
)
RETURNS JSONB
LANGUAGE plpgsql
SECURITY DEFINER
SET search_path = ''
AS $$
DECLARE
    v_staff_id UUID := public.current_staff_id();
    v_role TEXT := public.current_staff_role();
    v_task public.courier_tasks%ROWTYPE;
    v_order public.orders%ROWTYPE;
    v_task_type TEXT;
    v_proof_type TEXT;
BEGIN
    IF v_role IS NULL THEN
        RAISE EXCEPTION 'Sign in as an admin or courier first.';
    END IF;

    IF p_new_status NOT IN (
        'On the way to pickup',
        'Picked up',
        'On the way to customer',
        'Delivered'
    ) THEN
        RAISE EXCEPTION 'Invalid courier progress status.';
    END IF;

    v_task_type := CASE
        WHEN p_new_status IN ('On the way to pickup', 'Picked up') THEN 'PICKUP'
        ELSE 'DELIVERY'
    END;
    v_proof_type := CASE
        WHEN p_new_status = 'Picked up' THEN 'PICKUP'
        WHEN p_new_status = 'Delivered' THEN 'DELIVERY'
        ELSE NULL
    END;

    SELECT *
    INTO v_order
    FROM public.orders
    WHERE order_id = p_order_id
    FOR UPDATE;

    IF NOT FOUND THEN
        RAISE EXCEPTION 'Order not found.';
    END IF;

    IF p_task_id IS NULL THEN
        RAISE EXCEPTION 'Courier task is required.';
    END IF;

    SELECT *
    INTO v_task
    FROM public.courier_tasks
    WHERE task_id = p_task_id
      AND order_id = p_order_id
      AND task_type = v_task_type
    FOR UPDATE;

    IF NOT FOUND THEN
        RAISE EXCEPTION 'Matching courier task not found.';
    END IF;

    IF v_role = 'Courier'
       AND (v_task.courier_id IS DISTINCT FROM v_staff_id OR v_task.status <> 'PENDING') THEN
        RAISE EXCEPTION 'This task is not assigned to the signed-in courier.';
    END IF;

    IF p_new_status = 'On the way to pickup'
       AND (v_order.pickup_method <> 'COURIER_PICKUP'
            OR v_order.status <> 'Awaiting pickup') THEN
        RAISE EXCEPTION 'Order is not awaiting courier pickup.';
    ELSIF p_new_status = 'Picked up'
       AND v_order.status <> 'On the way to pickup' THEN
        RAISE EXCEPTION 'Courier must start the pickup route first.';
    ELSIF p_new_status = 'On the way to customer'
       AND (v_order.return_method <> 'COURIER_DELIVERY'
            OR v_order.status <> 'Ready for delivery') THEN
        RAISE EXCEPTION 'Order is not ready for courier delivery.';
    ELSIF p_new_status = 'On the way to customer'
       AND v_order.delivery_eligible_at > clock_timestamp() THEN
        RAISE EXCEPTION 'This order is not eligible for delivery yet.';
    ELSIF p_new_status = 'Delivered'
       AND v_order.status <> 'On the way to customer' THEN
        RAISE EXCEPTION 'Courier must start the delivery route first.';
    END IF;

    IF v_proof_type IS NOT NULL THEN
        IF p_proof_path IS NULL OR p_task_id IS NULL THEN
            RAISE EXCEPTION 'A task and proof photo are required for this status.';
        END IF;
        IF split_part(p_proof_path, '/', 1) <> p_order_id::TEXT
           OR split_part(p_proof_path, '/', 2) <> p_task_id::TEXT THEN
            RAISE EXCEPTION 'Proof photo path does not match the order and task.';
        END IF;

        INSERT INTO public.delivery_proofs (
            order_id,
            task_id,
            courier_id,
            proof_type,
            photo_url,
            notes
        )
        VALUES (
            p_order_id,
            p_task_id,
            v_staff_id,
            v_proof_type,
            p_proof_path,
            p_notes
        );

        UPDATE public.courier_tasks
        SET status = 'COMPLETED'
        WHERE task_id = p_task_id;
    END IF;

    UPDATE public.orders
    SET status = p_new_status
    WHERE order_id = p_order_id
    RETURNING * INTO v_order;

    RETURN TO_JSONB(v_order);
END;
$$;


-- A customer who collects from the outlet does not need courier proof.

CREATE OR REPLACE FUNCTION public.complete_customer_pickup(p_order_id UUID)
RETURNS JSONB
LANGUAGE plpgsql
SECURITY DEFINER
SET search_path = ''
AS $$
DECLARE
    v_order public.orders%ROWTYPE;
BEGIN
    IF public.current_staff_role() IS DISTINCT FROM 'Admin' THEN
        RAISE EXCEPTION 'Only admins can complete an outlet pickup.';
    END IF;

    UPDATE public.orders
    SET status = 'Delivered'
    WHERE order_id = p_order_id
      AND return_method = 'CUSTOMER_PICKUP'
      AND status = 'Ready for delivery'
    RETURNING * INTO v_order;

    IF NOT FOUND THEN
        RAISE EXCEPTION 'Order is not ready for customer pickup.';
    END IF;

    RETURN TO_JSONB(v_order);
END;
$$;


-- Private storage for proof photos.

INSERT INTO storage.buckets (
    id,
    name,
    public,
    file_size_limit,
    allowed_mime_types
)
VALUES (
    'delivery-proofs',
    'delivery-proofs',
    FALSE,
    10485760,
    ARRAY['image/jpeg', 'image/png', 'image/webp']
)
ON CONFLICT (id) DO UPDATE
SET public = FALSE,
    file_size_limit = 10485760,
    allowed_mime_types = ARRAY['image/jpeg', 'image/png', 'image/webp'];


-- Enable RLS and explicitly remove public/anonymous access.

ALTER TABLE public.users ENABLE ROW LEVEL SECURITY;
ALTER TABLE public.orders ENABLE ROW LEVEL SECURITY;
ALTER TABLE public.courier_tasks ENABLE ROW LEVEL SECURITY;
ALTER TABLE public.delivery_proofs ENABLE ROW LEVEL SECURITY;

DROP POLICY IF EXISTS users_staff_read ON public.users;
CREATE POLICY users_staff_read
ON public.users FOR SELECT TO authenticated
USING (
    auth_user_id = (SELECT auth.uid())
    OR public.current_staff_role() = 'Admin'
);

DROP POLICY IF EXISTS orders_staff_read ON public.orders;
CREATE POLICY orders_staff_read
ON public.orders FOR SELECT TO authenticated
USING (
    public.current_staff_role() = 'Admin'
    OR EXISTS (
        SELECT 1
        FROM public.courier_tasks AS task
        WHERE task.order_id = orders.order_id
          AND task.courier_id = public.current_staff_id()
    )
);

DROP POLICY IF EXISTS courier_tasks_staff_read ON public.courier_tasks;
CREATE POLICY courier_tasks_staff_read
ON public.courier_tasks FOR SELECT TO authenticated
USING (
    public.current_staff_role() = 'Admin'
    OR courier_id = public.current_staff_id()
);

DROP POLICY IF EXISTS courier_tasks_admin_assign ON public.courier_tasks;
CREATE POLICY courier_tasks_admin_assign
ON public.courier_tasks FOR UPDATE TO authenticated
USING (public.current_staff_role() = 'Admin')
WITH CHECK (public.current_staff_role() = 'Admin');

DROP POLICY IF EXISTS delivery_proofs_staff_read ON public.delivery_proofs;
CREATE POLICY delivery_proofs_staff_read
ON public.delivery_proofs FOR SELECT TO authenticated
USING (
    public.current_staff_role() = 'Admin'
    OR EXISTS (
        SELECT 1
        FROM public.courier_tasks AS task
        WHERE task.task_id = delivery_proofs.task_id
          AND task.courier_id = public.current_staff_id()
    )
);

DROP POLICY IF EXISTS delivery_proofs_upload_assigned ON storage.objects;
CREATE POLICY delivery_proofs_upload_assigned
ON storage.objects FOR INSERT TO authenticated
WITH CHECK (
    bucket_id = 'delivery-proofs'
    AND (
        public.current_staff_role() = 'Admin'
        OR EXISTS (
            SELECT 1
            FROM public.courier_tasks AS task
            WHERE task.courier_id = public.current_staff_id()
              AND task.order_id::TEXT = (storage.foldername(name))[1]
              AND task.task_id::TEXT = (storage.foldername(name))[2]
              AND task.status = 'PENDING'
        )
    )
);

DROP POLICY IF EXISTS delivery_proofs_read_assigned ON storage.objects;
CREATE POLICY delivery_proofs_read_assigned
ON storage.objects FOR SELECT TO authenticated
USING (
    bucket_id = 'delivery-proofs'
    AND (
        public.current_staff_role() = 'Admin'
        OR EXISTS (
            SELECT 1
            FROM public.courier_tasks AS task
            WHERE task.courier_id = public.current_staff_id()
              AND task.order_id::TEXT = (storage.foldername(name))[1]
              AND task.task_id::TEXT = (storage.foldername(name))[2]
        )
    )
);

REVOKE ALL ON public.users, public.orders, public.courier_tasks, public.delivery_proofs
FROM anon, authenticated;
GRANT SELECT ON public.users, public.orders, public.courier_tasks, public.delivery_proofs
TO authenticated;
GRANT UPDATE (courier_id, priority_rank, shift_date)
ON public.courier_tasks TO authenticated;
REVOKE ALL ON storage.objects FROM anon;
GRANT SELECT, INSERT ON storage.objects TO authenticated;

REVOKE ALL ON FUNCTION public.create_dispatch_order(
    TEXT, TEXT, TEXT, TEXT, TEXT, TEXT, TEXT, BOOLEAN, NUMERIC, NUMERIC
) FROM PUBLIC, anon;
REVOKE ALL ON FUNCTION public.mark_laundry_received(UUID) FROM PUBLIC, anon;
REVOKE ALL ON FUNCTION public.mark_order_ready(UUID) FROM PUBLIC, anon;
REVOKE ALL ON FUNCTION public.update_order_progress(UUID, UUID, TEXT, TEXT, TEXT)
FROM PUBLIC, anon;
REVOKE ALL ON FUNCTION public.complete_customer_pickup(UUID) FROM PUBLIC, anon;

GRANT EXECUTE ON FUNCTION public.create_dispatch_order(
    TEXT, TEXT, TEXT, TEXT, TEXT, TEXT, TEXT, BOOLEAN, NUMERIC, NUMERIC
) TO authenticated;
GRANT EXECUTE ON FUNCTION public.mark_laundry_received(UUID) TO authenticated;
GRANT EXECUTE ON FUNCTION public.mark_order_ready(UUID) TO authenticated;
GRANT EXECUTE ON FUNCTION public.update_order_progress(UUID, UUID, TEXT, TEXT, TEXT)
TO authenticated;
GRANT EXECUTE ON FUNCTION public.complete_customer_pickup(UUID) TO authenticated;


-- Indexes for date/area route grouping and staff assignment.

CREATE INDEX idx_orders_service_type ON public.orders(service_type);
CREATE INDEX idx_orders_zone_area ON public.orders(zone_area);
CREATE INDEX idx_orders_status ON public.orders(status);
CREATE INDEX idx_courier_tasks_courier_shift
    ON public.courier_tasks(courier_id, shift_date);
CREATE INDEX idx_courier_tasks_route
    ON public.courier_tasks(shift_date, status, priority_rank);
CREATE INDEX idx_delivery_proofs_order_id
    ON public.delivery_proofs(order_id);
