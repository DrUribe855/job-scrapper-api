<?php

namespace App\Http\Resources;

use Illuminate\Http\Request;
use Illuminate\Http\Resources\Json\JsonResource;

class JobResource extends JsonResource
{
    /**
     * Transform the resource into an array.
     *
     * @return array<string, mixed>
     */
    public function toArray(Request $request): array
    {
        return [
            'id' => $this->id,
            'portal_id' => $this->portal_id,
            'portal' => $this->whenLoaded('portal', function () {
                return [
                    'id' => $this->portal->id,
                    'name' => $this->portal->name,
                ];
            }),
            'external_id' => $this->external_id,
            'title' => $this->title,
            'company' => $this->company,
            'location' => $this->location,
            'salary' => $this->salary,
            'description' => $this->description,
            'url' => $this->url,
            'published_at' => $this->published_at?->toIso8601String(),
            'scraped_at' => $this->scraped_at?->toIso8601String(),
            'created_at' => $this->created_at?->toIso8601String(),
            'updated_at' => $this->updated_at?->toIso8601String(),
        ];
    }
}
