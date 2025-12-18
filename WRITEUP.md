# Write-up Template

### Analyze, choose, and justify the appropriate resource option for deploying the app.

For given problem statement clear choice is App Service :
Justification based on costs, availability, scalability, workflow

1. Costs => We only pay for app runtime, freee plan available which will be sufficient for givem case and it also provide auto shutdown whe app is idle.

2. Scalability => App service gives built-in scaling for horizontal and verticl scaling along with no infra changes needed.It will be best for web apps.

3. Availability => App service provides 99.95% SLA along with it is managed by Azure with automatic failover and health monitoring for Web apps.

4. Workflow => App service provide easiest deployment option like Create App Service → Push code → Done. 

5. Integration with Azure Service => Azure App Service provide native support for Sign in with Microsoft (Azure AD), Azure SQL, Azure Blob Storage

So, Azure app service is Perfect match for your project requirements.

### Assess app changes that would change your decision.

If the application requirements changed significantly, the deployment decision could shift from Azure App Service to a Virtual Machine. For example, if the CMS needed full control over the operating system, required custom system-level software, or depended on specific background services or schedulers that are not supported by App Service, a VM would be more suitable. Additionally, if the application handled very high and predictable traffic, required custom networking configurations, or needed to host multiple tightly coupled services on the same machine, a VM would offer greater flexibility. In such scenarios, the increased control and customization provided by a VM would justify the higher cost and management effort.
 