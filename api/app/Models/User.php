<?php

namespace App\Models;

use Illuminate\Database\Eloquent\Model;
use Illuminate\Database\Eloquent\Relations\HasMany;

class User extends Model
{
    /**
     * The attributes that are mass assignable.
     *
     * @var array<int, string>
     */
    protected $fillable = [
        'telegram_id',
        'discord_id',
        'username',
    ];

    /**
     * The attributes that should be cast.
     *
     * @var array<string, string>
     */
    protected $casts = [
        'telegram_id' => 'integer',
    ];

    /**
     * Indicates if the model should be timestamped.
     *
     * @var bool
     */
    public $timestamps = true;

    /**
     * The table associated with the model.
     *
     * @var string
     */
    protected $table = 'users';

    /**
     * Get the user's preferences.
     */
    public function preferences(): HasMany
    {
        return $this->hasMany(UserPreference::class);
    }

    /**
     * Get the user's active preferences.
     */
    public function activePreferences(): HasMany
    {
        return $this->hasMany(UserPreference::class)->where('is_active', true);
    }

    /**
     * Find a user by their Telegram ID.
     */
    public static function findByTelegramId(int $telegramId): ?self
    {
        return static::where('telegram_id', $telegramId)->first();
    }

    /**
     * Find a user by their Discord ID.
     */
    public static function findByDiscordId(string $discordId): ?self
    {
        return static::where('discord_id', $discordId)->first();
    }

    /**
     * Find or create a user by provider and ID.
     */
    public static function findOrCreateByProvider(string $provider, string|int $providerId, ?string $username = null): self
    {
        $user = match ($provider) {
            'telegram' => static::findByTelegramId((int) $providerId),
            'discord' => static::findByDiscordId($providerId),
            default => null,
        };

        if (!$user) {
            $user = static::create([
                'telegram_id' => $provider === 'telegram' ? $providerId : null,
                'discord_id' => $provider === 'discord' ? $providerId : null,
                'username' => $username,
            ]);
        }

        return $user;
    }
}
