<?php

namespace App\Http\Resources;

use Illuminate\Http\Request;
use Illuminate\Http\Resources\Json\JsonResource;

class PreferenceResource extends JsonResource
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
            'user_id' => $this->user_id,
            'keyword' => $this->keyword,
            'location' => $this->location,
            'portal_id' => $this->portal_id,
            'portal' => $this->whenLoaded('portal', function () {
                return $this->portal ? [
                    'id' => $this->portal->id,
                    'name' => $this->portal->name,
                ] : null;
            }),
            'min_salary' => $this->min_salary,
            'is_active' => $this->is_active,
            'created_at' => $this->created_at?->toIso8601String(),
            'updated_at' => $this->updated_at?->toIso8601String(),
        ];
    }
}
