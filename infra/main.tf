provider "azurerm" {
  features {}
}
resource "azurerm_resource_group" "main" {
  name     = "vocalis-rg"
  location = "East US"
}
resource "azurerm_container_app_environment" "env" {
  name                = "vocalis-env"
  location            = azurerm_resource_group.main.location
  resource_group_name = azurerm_resource_group.main.name
}
