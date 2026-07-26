<?php

use App\Http\Controllers\Api\JobController;
use App\Http\Controllers\Api\PreferenceController;
use App\Http\Controllers\Api\UserController;
use Illuminate\Support\Facades\Route;

/*
|--------------------------------------------------------------------------
| API Routes
|--------------------------------------------------------------------------
|
| Job Scraper API endpoints for bot consumption.
| All routes are protected by BotAuth and RateLimit middleware.
|
*/

// Public health check
Route::get('/health', function () {
    return response()->json([
        'status' => 'ok',
        'timestamp' => now()->toIso8601String(),
    ]);
});

// Jobs endpoints (public with rate limiting)
Route::middleware(['bot.ratelimit'])->group(function () {
    Route::get('/jobs', [JobController::class, 'index']);
    Route::get('/jobs/{id}', [JobController::class, 'show'])->where('id', '[0-9]+');
});

// User endpoints (authenticated via bot headers)
Route::middleware(['bot.auth', 'bot.ratelimit'])->group(function () {
    // User profile
    Route::get('/users/{provider}/{id}', [UserController::class, 'show'])
        ->where('provider', 'telegram|discord');

    // User job matches
    Route::get('/users/{provider}/{id}/matches', [UserController::class, 'matches'])
        ->where('provider', 'telegram|discord');

    // User preferences
    Route::prefix('users/{provider}/{id}/preferences')->group(function () {
        Route::get('/', [PreferenceController::class, 'index'])
            ->where('provider', 'telegram|discord');
        Route::post('/', [PreferenceController::class, 'store'])
            ->where('provider', 'telegram|discord');
        Route::delete('/{prefId}', [PreferenceController::class, 'destroy'])
            ->where('provider', 'telegram|discord')
            ->where('prefId', '[0-9]+');
    });
});
