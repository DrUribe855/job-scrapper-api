<?php

use Illuminate\Database\Migrations\Migration;
use Illuminate\Database\Schema\Blueprint;
use Illuminate\Support\Facades\Schema;

return new class extends Migration
{
    /**
     * Run the migrations.
     */
    public function up(): void
    {
        Schema::create('jobs', function (Blueprint $table) {
            $table->id();
            $table->foreignId('portal_id')->constrained('portals')->onDelete('cascade');
            $table->string('external_id', 255);
            $table->string('title', 500);
            $table->string('company', 255)->nullable();
            $table->string('location', 255)->nullable();
            $table->string('salary', 255)->nullable();
            $table->text('description')->nullable();
            $table->json('raw_data')->nullable();
            $table->text('url');
            $table->timestamp('published_at')->nullable();
            $table->timestamp('scraped_at')->useCurrent();
            $table->timestamps();

            $table->unique(['portal_id', 'external_id']);
        });
    }

    /**
     * Reverse the migrations.
     */
    public function down(): void
    {
        Schema::dropIfExists('jobs');
    }
};
