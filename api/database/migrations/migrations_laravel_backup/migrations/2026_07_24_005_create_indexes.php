<?php

use Illuminate\Database\Migrations\Migration;
use Illuminate\Support\Facades\DB;

return new class extends Migration
{
    /**
     * Run the migrations.
     *
     * Creates additional indexes on the jobs table for query performance.
     * Note: The jobs table already has primary key and unique constraint indexes.
     * This migration adds commonly used query optimization indexes.
     */
    public function up(): void
    {
        // Index on portal_id for filtering jobs by source
        DB::statement('CREATE INDEX idx_jobs_portal_id ON jobs (portal_id)');

        // Index on published_at for sorting by publication date
        // MySQL 8.0+ supports DESC indexes, but for broad compatibility use ascending
        // MySQL optimizer efficiently handles ORDER DESC with ascending indexes
        DB::statement('CREATE INDEX idx_jobs_published_at ON jobs (published_at)');

        // Index on title for keyword searches
        DB::statement('CREATE INDEX idx_jobs_title ON jobs (title)');

        // Index on location for geographic filtering
        DB::statement('CREATE INDEX idx_jobs_location ON jobs (location)');

        // Index on created_at for recent jobs queries
        DB::statement('CREATE INDEX idx_jobs_created_at ON jobs (created_at)');

        // Composite index for common query pattern: portal + published
        DB::statement('CREATE INDEX idx_jobs_portal_published ON jobs (portal_id, published_at)');
    }

    /**
     * Reverse the migrations.
     */
    public function down(): void
    {
        DB::statement('DROP INDEX idx_jobs_portal_id ON jobs');
        DB::statement('DROP INDEX idx_jobs_published_at ON jobs');
        DB::statement('DROP INDEX idx_jobs_title ON jobs');
        DB::statement('DROP INDEX idx_jobs_location ON jobs');
        DB::statement('DROP INDEX idx_jobs_created_at ON jobs');
        DB::statement('DROP INDEX idx_jobs_portal_published ON jobs');
    }
};
