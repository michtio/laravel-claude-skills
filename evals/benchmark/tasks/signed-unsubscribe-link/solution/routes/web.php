<?php

use App\Http\Controllers\UnsubscribeController;
use Illuminate\Support\Facades\Route;

Route::get('/', function () {
    return view('welcome');
});

Route::get('/newsletter/unsubscribe/{subscriber}', UnsubscribeController::class)
    ->middleware('signed')
    ->name('newsletter.unsubscribe');
