<?php

namespace App\Http\Middleware;

use App\Models\User;
use Closure;
use Illuminate\Http\Request;
use Symfony\Component\HttpFoundation\Response;

class BotAuth
{
    /**
     * Handle an incoming request.
     *
     * Validates bot authentication via X-Telegram-Id or X-Discord-Id header.
     * This middleware is used for bot-to-API authentication.
     *
     * @param  \Closure(\Illuminate\Http\Request): (\Symfony\Component\HttpFoundation\Response)  $next
     */
    public function handle(Request $request, Closure $next): Response
    {
        $telegramId = $request->header('X-Telegram-Id');
        $discordId = $request->header('X-Discord-Id');
        $username = $request->header('X-Username');

        if (!$telegramId && !$discordId) {
            return response()->json([
                'error' => 'Unauthorized',
                'message' => 'Missing authentication headers. Provide X-Telegram-Id or X-Discord-Id header.',
            ], 401);
        }

        // Validate telegram_id is numeric
        if ($telegramId && !is_numeric($telegramId)) {
            return response()->json([
                'error' => 'Unauthorized',
                'message' => 'Invalid X-Telegram-Id header. Must be a numeric string.',
            ], 401);
        }

        // Find or create user
        $provider = $telegramId ? 'telegram' : 'discord';
        $providerId = $telegramId ?: $discordId;

        $user = User::findOrCreateByProvider($provider, $providerId, $username);

        // Add user to request for use in controllers
        $request->merge(['auth_user' => $user]);

        return $next($request);
    }
}
