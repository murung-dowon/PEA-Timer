#!/bin/bash
cd "$(dirname "$0")"
pip install -q flask requests
python app.py
