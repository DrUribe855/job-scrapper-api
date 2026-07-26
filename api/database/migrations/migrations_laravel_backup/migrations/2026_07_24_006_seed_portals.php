<?php

use Illuminate\Database\Migrations\Migration;
use Illuminate\Support\Facades\DB;

return new class extends Migration
{
    /**
     * Run the migrations.
     *
     * Seeds initial portal data for job scraping sources.
     */
    public function up(): void
    {
        DB::table('portals')->insert([
            [
                'name' => 'linkedin',
                'base_url' => 'https://www.linkedin.com',
                'is_active' => true,
                'created_at' => now(),
                'updated_at' => now(),
            ],
            [
                'name' => 'indeed',
                'base_url' => 'https://www.indeed.com',
                'is_active' => true,
                'created_at' => now(),
                'updated_at' => now(),
            ],
            [
                'name' => 'computrabajo',
                'base_url' => 'https://www.computrabajo.com',
                'is_active' => true,
                'created_at' => now(),
                'updated_at' => now(),
            ],
        ]);
    }

    /**
     * Reverse the migrations.
     */
    public function down(): void
    {
        DB::table('portals')->whereIn('name', ['linkedin', 'indeed', 'computrabajo'])->delete();
    }
};
