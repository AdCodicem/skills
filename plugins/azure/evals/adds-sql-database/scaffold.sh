#!/usr/bin/env bash
# Writes a site's Bicep infrastructure without a database into the run's working directory.
set -euo pipefail

mkdir -p infra

cat > 'infra/main.bicep' <<'FIXTURE'
targetScope = 'resourceGroup'

@description('Region of the site\'s regional resources.')
param location string

@description('Name of the site.')
param siteName string

module logs 'br/public:avm/res/operational-insights/workspace:0.16.2' = {
  params: {
    name: 'log-${siteName}'
    location: location
  }
}
FIXTURE

cat > 'infra/main.bicepparam' <<'FIXTURE'
using 'main.bicep'

param location = 'francecentral'
param siteName = 'recipes'
FIXTURE
