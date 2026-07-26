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
        Schema::create('users', function (Blueprint $table) {
            $table->id();
            $table->bigInteger('telegram_id')->unique()->nullable();
            $table->string('discord_id', 50)->unique()->nullable();
            $table->string('username', 255)->nullable();
            $table->timestamps();
        });

        // Note: MySQL CHECK constraints are supported but often ignored by the optimizer.
        // Application-level validation should enforce telegram_id OR discord_id requirement.

        Schema::table('users', function (Blueprint $table) {
            $table->index('telegram_id');
            $table->index('discord_id');
        });
    }

    /**
     * Reverse the migrations.
     */
    public function down(): void
    {
        Schema::dropIfExists('users');
    }
};
