param location string = 'eastus'
resource rg 'Microsoft.Resources/resourceGroups@2021-04-01' = {
  name: 'vocalis-rg'
  location: location
}
resource aca 'Microsoft.App/managedEnvironments@2023-05-01' = {
  name: 'vocalis-env'
  location: location
  properties: {}
  dependsOn: [rg]
}
