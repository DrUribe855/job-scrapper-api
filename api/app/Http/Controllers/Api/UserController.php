<?php

namespace App\Http\Controllers\Api;

use App\Http\Controllers\Controller;
use App\Http\Resources\UserResource;
use App\Models\User;
use Illuminate\Http\JsonResponse;
use Illuminate\Http\Request;

class UserController extends Controller
{
    /**
     * Get a user by provider and ID.
     *
     * @param string $provider
     * @param string $providerId
     * @return UserResource|JsonResponse
     */
    public function show(string $provider, string $providerId): UserResource|JsonResponse
    {
        if (!in_array($provider, ['telegram', 'discord'])) {
            return response()->json([
                'error' => 'Bad Request',
                'message' => 'Invalid provider. Must be telegram or discord.',
            ], 400);
        }

        $user = match ($provider) {
            'telegram' => User::findByTelegramId((int) $providerId),
            'discord' => User::findByDiscordId($providerId),
        };

        if (!$user) {
            return response()->json([
                'error' => 'Not Found',
                'message' => 'User not found.',
            ], 404);
        }

        return new UserResource($user->load('preferences'));
    }

    /**
     * Get jobs matching a user's preferences.
     *
     * @param Request $request
     * @param string $provider
     * @param string $providerId
     * @return JsonResponse
     */
    public function matches(Request $request, string $provider, string $providerId): JsonResponse
    {
        if (!in_array($provider, ['telegram', 'discord'])) {
            return response()->json([
                'error' => 'Bad Request',
                'message' => 'Invalid provider. Must be telegram or discord.',
            ], 400);
        }

        $user = match ($provider) {
            'telegram' => User::findByTelegramId((int) $providerId),
            'discord' => User::findByDiscordId($providerId),
        };

        if (!$user) {
            return response()->json([
                'error' => 'Not Found',
                'message' => 'User not found. Register first with /start.',
            ], 404);
        }

        $preferences = $user->activePreferences;
        $perPage = min((int) $request->query('per_page', 15), 100);

        // If no preferences, return recent jobs
        if ($preferences->isEmpty()) {
            $jobs = \App\Models\Job::query()
                ->with('portal')
                ->where('published_at', '>=', now()->subHours(24))
                ->orderBy('published_at', 'desc')
                ->paginate($perPage);

            return response()->json([
                'data' => \App\Http\Resources\JobResource::collection($jobs->items()),
                'meta' => [
                    'current_page' => $jobs->currentPage(),
                    'last_page' => $jobs->lastPage(),
                    'per_page' => $jobs->perPage(),
                    'total' => $jobs->total(),
                ],
                'suggestion' => 'Set preferences with /set to get personalized results.',
            ]);
        }

        // Build query for all preferences (OR logic)
        $query = \App\Models\Job::query()
            ->with('portal')
            ->where(function ($q) use ($preferences) {
                foreach ($preferences as $pref) {
                    $q->orWhere(function ($subQ) use ($pref) {
                        $subQ->byPortal($pref->portal_id)
                             ->keyword($pref->keyword)
                             ->location($pref->location);
                    });
                }
            })
            ->orderBy('published_at', 'desc');

        $jobs = $query->paginate($perPage);

        return response()->json([
            'data' => \App\Http\Resources\JobResource::collection($jobs->items()),
            'meta' => [
                'current_page' => $jobs->currentPage(),
                'last_page' => $jobs->lastPage(),
                'per_page' => $jobs->perPage(),
                'total' => $jobs->total(),
            ],
            'preferences_matched' => $preferences->count(),
        ]);
    }
}
