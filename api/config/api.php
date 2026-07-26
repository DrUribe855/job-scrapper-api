<?php

return [

    /*
    |--------------------------------------------------------------------------
    | API Rate Limits
    |--------------------------------------------------------------------------
    |
    | Rate limits for the Job Scraper API.
    | These limits are applied per telegram_id and per IP address.
    |
    */

    'rate_limit' => [
        // Requests per minute per telegram_id
        'telegram' => env('API_RATE_LIMIT_TELEGRAM', 60),

        // Requests per minute per IP address
        'ip' => env('API_RATE_LIMIT_IP', 120),
    ],

];
