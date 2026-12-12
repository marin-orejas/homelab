variable "state_passphrase" {
  description = "Passphrase that encrypts the state and plan files"
  type        = string
  sensitive   = true
}

variable "budget_email" {
  description = "E-mail address that gets the AWS budget alerts"
  type        = string
  sensitive   = true
}
