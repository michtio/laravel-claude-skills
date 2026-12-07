<?php

use Illuminate\Support\Facades\Route;

Route::get('/', function () {
    return view('welcome');
});

Route::get('/exports/report', fn () => response()->json(['status' => 'queued']))
    ->middleware('throttle:exports')
    ->name('exports.report');
