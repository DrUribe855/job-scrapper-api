<?php

namespace App\Http\Controllers\Api;

use App\Http\Controllers\Controller;
use App\Http\Resources\PreferenceResource;
use App\Models\Portal;
use App\Models\UserPreference;
use Illuminate\Http\JsonResponse;
use Illuminate\Http\Request;

class PreferenceController extends Controller
{
    /**
     * Get a user's preferences.
     *
     * @param string $provider
     * @param string $providerId
     * @return JsonResponse
     */
    public function index(string $provider, string $providerId): JsonResponse
    {
        $user = $this->getUser($provider, $providerId);

        if (!$user) {
            return response()->json([
                'error' => 'Not Found',
                'message' => 'User not found.',
            ], 404);
        }

        $preferences = $user->preferences()
            ->with('portal')
            ->where('is_active', true)
            ->orderBy('created_at', 'desc')
            ->get();

        return response()->json([
            'data' => PreferenceResource::collection($preferences),
        ]);
    }

    /**
     * Create a new preference for a user.
     *
     * @param Request $request
     * @param string $provider
     * @param string $providerId
     * @return JsonResponse
     */
    public function store(Request $request, string $provider, string $providerId): JsonResponse
    {
        $user = $this->getUser($provider, $providerId);

        if (!$user) {
            return response()->json([
                'error' => 'Not Found',
                'message' => 'User not found.',
            ], 404);
        }

        $validated = $request->validate([
            'keyword' => 'nullable|string|max:255',
            'location' => 'nullable|string|max:255',
            'portal_id' => 'nullable|integer|exists:portals,id',
            'min_salary' => 'nullable|string|max:100',
        ]);

        // Normalize keyword and location to lowercase for consistency
        $keyword = isset($validated['keyword']) ? strtolower(trim($validated['keyword'])) : null;
        $location = isset($validated['location']) ? strtolower(trim($validated['location'])) : null;

        // Check if similar preference already exists (case-insensitive)
        $existing = $user->preferences()
            ->whereRaw('LOWER(keyword) = ?', [$keyword ?? ''])
            ->whereRaw('LOWER(location) = ?', [$location ?? ''])
            ->where('portal_id', $validated['portal_id'] ?? null)
            ->where('is_active', true)
            ->first();

        if ($existing) {
            return response()->json([
                'error' => 'Conflict',
                'message' => 'A similar preference already exists.',
                'existing_preference' => new PreferenceResource($existing),
            ], 409);
        }

        $preference = $user->preferences()->create([
            'keyword' => $keyword,
            'location' => $location,
            'portal_id' => $validated['portal_id'] ?? null,
            'min_salary' => $validated['min_salary'] ?? null,
            'is_active' => true,
        ]);

        $preference->load('portal');

        return response()->json([
            'data' => new PreferenceResource($preference),
            'message' => 'Preference created successfully.',
        ], 201);
    }

    /**
     * Delete a preference.
     *
     * @param string $provider
     * @param string $providerId
     * @param int $prefId
     * @return JsonResponse
     */
    public function destroy(string $provider, string $providerId, int $prefId): JsonResponse
    {
        $user = $this->getUser($provider, $providerId);

        if (!$user) {
            return response()->json([
                'error' => 'Not Found',
                'message' => 'User not found.',
            ], 404);
        }

        $preference = $user->preferences()->find($prefId);

        if (!$preference) {
            return response()->json([
                'error' => 'Not Found',
                'message' => 'Preference not found.',
            ], 404);
        }

        // Hard delete - remove from database
        $preference->delete();

        return response()->json([
            'message' => 'Preference deleted successfully.',
        ]);
    }

    /**
     * Get user by provider.
     *
     * @param string $provider
     * @param string $providerId
     * @return \App\Models\User|null
     */
    private function getUser(string $provider, string $providerId): ?\App\Models\User
    {
        if (!in_array($provider, ['telegram', 'discord'])) {
            return null;
        }

        return match ($provider) {
            'telegram' => \App\Models\User::findByTelegramId((int) $providerId),
            'discord' => \App\Models\User::findByDiscordId($providerId),
        };
    }
}
