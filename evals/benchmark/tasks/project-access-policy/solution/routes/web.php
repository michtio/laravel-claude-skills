<?php

use App\Http\Controllers\ProjectController;
use Illuminate\Support\Facades\Route;

Route::get('/', function () {
    return view('welcome');
});

Route::get('/projects/{project}', [ProjectController::class, 'show'])
    ->middleware('auth')
    ->name('projects.show');
