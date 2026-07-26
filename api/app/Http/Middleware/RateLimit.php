<?php

namespace App\Http\Middleware;

use Closure;
use Illuminate\Http\Request;
use Illuminate\Support\Facades\RateLimiter;
use Symfony\Component\HttpFoundation\Response;

class RateLimit
{
    /**
     * Handle an incoming request.
     *
     * Implements rate limiting:
     * - 60 requests per minute per telegram_id
     * - 120 requests per minute per IP address
     *
     * @param  \Closure(\Illuminate\Http\Request): (\Symfony\Component\HttpFoundation\Response)  $next
     */
    public function handle(Request $request, Closure $next): Response
    {
        $telegramId = $request->header('X-Telegram-Id');
        $ip = $request->ip();

        // Rate limit by telegram_id if available
        if ($telegramId) {
            $telegramKey = 'telegram:' . $telegramId;
            $telegramLimit = config('api.rate_limit.telegram', 60);

            if (RateLimiter::tooManyAttempts($telegramKey, $telegramLimit)) {
                $seconds = RateLimiter::availableIn($telegramKey);
                return response()->json([
                    'error' => 'Too Many Requests',
                    'message' => 'Rate limit exceeded. Try again in ' . $seconds . ' seconds.',
                    'retry_after' => $seconds,
                ], 429)->withHeaders([
                    'Retry-After' => $seconds,
                    'X-RateLimit-Limit' => $telegramLimit,
                    'X-RateLimit-Remaining' => 0,
                ]);
            }

            RateLimiter::hit($telegramKey, 60);
        }

        // Rate limit by IP address
        $ipKey = 'ip:' . $ip;
        $ipLimit = config('api.rate_limit.ip', 120);

        if (RateLimiter::tooManyAttempts($ipKey, $ipLimit)) {
            $seconds = RateLimiter::availableIn($ipKey);
            return response()->json([
                'error' => 'Too Many Requests',
                'message' => 'IP rate limit exceeded. Try again in ' . $seconds . ' seconds.',
                'retry_after' => $seconds,
            ], 429)->withHeaders([
                'Retry-After' => $seconds,
                'X-RateLimit-Limit' => $ipLimit,
                'X-RateLimit-Remaining' => 0,
            ]);
        }

        RateLimiter::hit($ipKey, 60);

        $response = $next($request);

        // Add rate limit headers to response
        if ($telegramId) {
            $telegramLimit = config('api.rate_limit.telegram', 60);
            $remaining = max(0, $telegramLimit - RateLimiter::attempts($telegramKey));
            $response->headers->set('X-RateLimit-Limit', $telegramLimit);
            $response->headers->set('X-RateLimit-Remaining', $remaining);
        }

        return $response;
    }
}
