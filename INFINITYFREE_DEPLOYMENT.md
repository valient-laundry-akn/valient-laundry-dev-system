# InfinityFree Shared Hosting Deployment Guide

This application is built specifically for **InfinityFree** (PHP 8.x + MySQL + static HTML/CSS/JS) with **zero Node.js, Python, or Supabase dependencies**.

---

## Step 1: Create an InfinityFree Account & Hosting Volume
1. Go to [https://www.infinityfree.com](https://www.infinityfree.com) and register a free account.
2. Click **Create Account** to set up a free subdomain (e.g., `valient-dispatch.rf.gd`) or connect your custom domain.
3. Wait a few minutes for the hosting account status to become **Active**, then click **Control Panel (VistaPanel)**.

## Step 2: Create a MySQL Database
1. In **VistaPanel**, scroll to **Databases** and click **MySQL Databases**.
2. Enter a database name suffix (e.g., `valient`) and click **Create Database**.
3. Note down the 4 values shown on the MySQL Databases page:
   - **MySQL Hostname** (e.g., `sql302.infinityfree.com`)
   - **MySQL Database Name** (e.g., `if0_12345678_valient`)
   - **MySQL Username** (e.g., `if0_12345678`)
   - **MySQL Password** (your VistaPanel / hosting account password)

## Step 3: Import `database.sql` via phpMyAdmin
1. In **VistaPanel**, open **phpMyAdmin** (or click **Admin** next to your newly created database).
2. In phpMyAdmin, select your database (`if0_12345678_valient`) in the left sidebar.
3. Click the **Import** tab at the top.
4. Click **Choose File**, select `database.sql` from this project, and click **Go** (or **Import**).
5. Verify that all 8 tables (`users`, `staff_profiles`, `customers`, `orders`, `couriers`, `courier_assignments`, `delivery_status`, `proof_of_delivery`) appear in the left sidebar.

## Step 4: Configure Database Credentials
1. Inside the project folder, copy `config/database.example.php` to `config/database.local.php`.
2. Edit `config/database.local.php` and fill in your InfinityFree MySQL details from Step 2:
   ```php
   <?php
   return [
       'host'    => 'sql302.infinityfree.com',
       'port'    => '3306',
       'dbname'  => 'if0_12345678_valient',
       'user'    => 'if0_12345678',
       'pass'    => 'YOUR_MYSQL_PASSWORD',
       'charset' => 'utf8mb4',
   ];
   ```
3. Do **not** commit `config/database.local.php` to public Git repositories.

## Step 5: Upload Application Files
1. Connect via **FTP** (FileZilla) using the FTP credentials in your InfinityFree Client Area, or open the **Online File Manager**.
2. Navigate into the `htdocs/` folder of your domain.
3. Upload all contents of `valient-laundry-dispatch/` into `htdocs/`:
   - `index.html`, `.htaccess`
   - `api/`, `assets/`, `config/`, `css/`, `includes/`, `js/`, `uploads/`
4. Ensure `uploads/proofs/` exists and is writable (chmod `755`).

## Step 6: Test the Deployed Website
1. Open your live domain (`https://your-subdomain.rf.gd/`).
2. Sign in with the Admin account (`admin@valientlaundry.local` / `Admin@1234`) and verify:
   - Dashboard KPIs and Jababeka GIS Map load.
   - Creating a new order saves to MySQL.
   - Assigning a courier works.
3. Sign out and sign in with a Courier account (`rina@valientlaundry.local` / `Courier@1234`) on a mobile phone:
   - View Task Queue & GIS Map.
   - Update a task to **On the Way**.
   - Upload a proof photo and verify it appears in Admin **Monitoring & Proofs**.
4. Change the default passwords in `users` (using PHP `password_hash()`) if deploying for real customer operations.
