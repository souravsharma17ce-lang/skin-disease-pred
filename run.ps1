#!/usr/bin/env pwsh

# AI-Based Disease Prediction System Launcher
# This script runs the Flask application using the system Python

$pythonPath = "C:\Users\soura\AppData\Local\Programs\Python\Python313\python.exe"
$scriptDir = Split-Path -Parent $MyInvocation.MyCommand.Path

if (-not (Test-Path $pythonPath)) {
    Write-Host "Error: Python not found at $pythonPath" -ForegroundColor Red
    exit 1
}

Write-Host "Starting AI-Based Disease Prediction System..." -ForegroundColor Green
Write-Host "Python: $pythonPath" -ForegroundColor Cyan
Write-Host ""

Set-Location $scriptDir
& $pythonPath app.py
