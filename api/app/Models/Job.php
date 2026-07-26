<?php

namespace App\Models;

use Illuminate\Database\Eloquent\Model;
use Illuminate\Database\Eloquent\Relations\BelongsTo;

class Job extends Model
{
    /**
     * The attributes that are mass assignable.
     *
     * @var array<int, string>
     */
    protected $fillable = [
        'portal_id',
        'external_id',
        'title',
        'company',
        'location',
        'salary',
        'description',
        'raw_data',
        'url',
        'published_at',
        'scraped_at',
    ];

    /**
     * The attributes that should be cast.
     *
     * @var array<string, string>
     */
    protected $casts = [
        'portal_id' => 'integer',
        'raw_data' => 'array',
        'published_at' => 'datetime',
        'scraped_at' => 'datetime',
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
    protected $table = 'jobs';

    /**
     * Get the portal that owns the job.
     */
    public function portal(): BelongsTo
    {
        return $this->belongsTo(Portal::class);
    }

    /**
     * Scope a query to filter by keyword.
     */
    public function scopeKeyword($query, ?string $keyword)
    {
        if (!$keyword) {
            return $query;
        }

        $keyword = strtolower($keyword);

        return $query->where(function ($q) use ($keyword) {
            $q->whereRaw('LOWER(title) LIKE ?', ["%{$keyword}%"])
              ->orWhereRaw('LOWER(company) LIKE ?', ["%{$keyword}%"])
              ->orWhereRaw('LOWER(description) LIKE ?', ["%{$keyword}%"]);
        });
    }

    /**
     * Scope a query to filter by location.
     */
    public function scopeLocation($query, ?string $location)
    {
        if (!$location) {
            return $query;
        }

        return $query->where('location', 'LIKE', "%{$location}%");
    }

    /**
     * Scope a query to filter by portal.
     */
    public function scopeByPortal($query, ?int $portalId)
    {
        if (!$portalId) {
            return $query;
        }

        return $query->where('portal_id', $portalId);
    }

    /**
     * Scope a query to get recent jobs.
     */
    public function scopeRecent($query, int $hours = 24)
    {
        return $query->where('published_at', '>=', now()->subHours($hours));
    }
}
