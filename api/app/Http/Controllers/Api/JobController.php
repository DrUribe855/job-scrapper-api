<?php

namespace App\Http\Controllers\Api;

use App\Http\Controllers\Controller;
use App\Http\Resources\JobResource;
use App\Models\Job;
use App\Models\Portal;
use Illuminate\Http\JsonResponse;
use Illuminate\Http\Request;
use Illuminate\Http\Resources\Json\AnonymousResourceCollection;

class JobController extends Controller
{
    /**
     * Display a listing of jobs.
     *
     * @param Request $request
     * @return JsonResponse
     */
    public function index(Request $request): JsonResponse
    {
        $keyword = $request->query('keyword');
        $location = $request->query('location');
        $portalId = $request->query('portal');
        $page = (int) $request->query('page', 1);
        $perPage = min((int) $request->query('per_page', 15), 100);

        $query = Job::query()
            ->with('portal')
            ->byPortal($portalId)
            ->keyword($keyword)
            ->location($location)
            ->orderBy('published_at', 'desc');

        $jobs = $query->paginate($perPage, ['*'], 'page', $page);

        // Get the most recent scrape time for header
        $lastScraped = Job::where('portal_id', $portalId)
            ->max('scraped_at');

        $dataFresh = $lastScraped
            ? now()->diffInHours($lastScraped) < 12
            : false;

        return response()->json([
            'data' => JobResource::collection($jobs->items()),
            'meta' => [
                'current_page' => $jobs->currentPage(),
                'last_page' => $jobs->lastPage(),
                'per_page' => $jobs->perPage(),
                'total' => $jobs->total(),
            ],
            'data_fresh' => $dataFresh,
        ])->header('Last-Scraped-At', $lastScraped?->toIso8601String());
    }

    /**
     * Display the specified job.
     *
     * @param int $id
     * @return JobResource|JsonResponse
     */
    public function show(int $id): JobResource|JsonResponse
    {
        $job = Job::with('portal')->find($id);

        if (!$job) {
            return response()->json([
                'error' => 'Not Found',
                'message' => 'Job not found.',
            ], 404);
        }

        return new JobResource($job);
    }
}
