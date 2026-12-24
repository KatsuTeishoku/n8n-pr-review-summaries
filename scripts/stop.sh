#!/usr/bin/env bash
source "$(dirname "$0")/lib.sh"
$DK compose --profile standalone down
echo "Project 11 stack stopped."
