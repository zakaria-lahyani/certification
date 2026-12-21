# Examen blanc — AZ-104 Microsoft Azure Administrator
> 50 questions · 100 minutes · conditions réelles. Score indicatif : % de bonnes réponses ; viser ≥ 80 % (la barre officielle est 700/1000, score pondéré non publié).
> Répartition : Identités et gouvernance 12 · Stockage 9 · Compute 12 · Réseau 10 · Monitoring et maintenance 7 (milieu des fourchettes officielles).
> Les séries oui/non et l'étude de cas : ne pas revenir en arrière, comme à l'examen.
> Reporter le score par domaine dans [suivi.md](suivi.md).

*Basé sur les compétences mesurées au 17 avril 2026 (guide d'étude vérifié le 20/12/2026, toujours en vigueur). Une question à choix multiple ou à remettre dans l'ordre ne rapporte le point que si la réponse est entièrement juste. Les dates de retrait citées dans les explications sont regroupées dans la table [Retraits et renommages](fiche-synthese.md#retraits-et-renommages) de la fiche de synthèse.*

## Questions

### Q1
User1 is assigned the **Global Administrator** role in Microsoft Entra ID. User1 has no Azure role assignments and cannot see any subscriptions in the tenant. You need User1 to be able to grant access to all Azure subscriptions and management groups in the tenant. The solution must use the fewest steps.

What should you do?

- A. Assign User1 the Privileged Role Administrator role in Microsoft Entra ID.
- B. Sign in as User1 and, in Microsoft Entra ID > Properties, set **Access management for Azure resources** to **Yes**.
- C. Sign in as User1 and assign User1 the Owner role at the Tenant Root Group.
- D. Assign User1 the Billing Administrator role in Microsoft Entra ID.

### Q2
You have the following hierarchy: management group **MG1** contains subscription **Sub1**. Sub1 contains resource group **RG1**, which contains virtual machine **VM1**, and resource group **RG2**.

User1 has these role assignments:
- **Reader** at MG1
- **Virtual Machine Contributor** at RG1

What can User1 do?

- A. Read all resources in Sub1, and start, restart, and resize VM1.
- B. Read resources in RG1 only, and start VM1.
- C. Read all resources in Sub1, and assign the Reader role to other users on VM1.
- D. Read all resources in Sub1, and delete RG2.

### Q3
You need to make sure that every user whose **department** attribute is `Sales` automatically gets a Microsoft 365 E5 license, including users created later. Your tenant has Microsoft Entra ID P1 licenses.

Which **two** actions should you perform? Each correct answer is part of the solution. **Choose two.**

- A. Create a security group with the **Assigned** membership type.
- B. Create a security group with the **Dynamic User** membership type and the rule `(user.department -eq "Sales")`.
- C. Add the new group as a member of an existing group that already has the license assigned.
- D. Assign the Microsoft 365 E5 license to the new group.
- E. Create an administrative unit for Sales and assign the license to the administrative unit.

### Q4
Your users are synchronized from on-premises Active Directory Domain Services by using Microsoft Entra Connect Sync. Users must be able to reset forgotten passwords from the cloud, and the new password must be written back to the on-premises directory.

Which license, at minimum, must each user have?

- A. Microsoft Entra ID Free
- B. Microsoft 365 Business Standard
- C. Microsoft Entra ID P1
- D. Microsoft Entra ID P2

### Q5
You must prevent anyone from creating virtual machines in Sub1 unless the VM size is in the D-series. Existing VMs that use other sizes must be reported as non-compliant but must **not** be modified or deleted.

You plan to assign the built-in policy **Allowed virtual machine size SKUs**. Which effect does the policy use to meet the requirement?

- A. Audit
- B. Modify, with a remediation task
- C. DeployIfNotExists
- D. Deny

### Q6
Resource group RG1 contains virtual machine VM1 and storage account st1. Before any lock existed, User1 was assigned the **Contributor** role on RG1 and the **Storage Blob Data Contributor** role on st1. You then apply a **ReadOnly** lock to RG1.

Which operation can User1 still perform?

- A. Restart VM1.
- B. Upload a blob to an existing container in st1 by signing in with Microsoft Entra ID (for example, `az storage blob upload --auth-mode login`).
- C. List the access keys of st1.
- D. Create a new blob container in st1 by using an Azure Resource Manager (control-plane) operation such as `az storage container-rm create`.

### Q7
The monthly budget of resource group **RG-Data** is 5,000 USD. When actual costs reach 80% of the budget, the finance team must receive an email and an Azure Automation runbook must shut down the development VMs.

Which **two** actions should you perform? **Choose two.**

- A. Create a budget scoped to RG-Data with an alert condition at 80% of actual cost and the finance team as recipients.
- B. Create an Azure Advisor alert for cost recommendations.
- C. Apply a CanNotDelete lock to RG-Data.
- D. Configure the budget alert to trigger an action group that starts the Automation runbook.
- E. Assign an Azure Policy definition that uses the denyAction effect at RG-Data.

### Q8
Your tenant has three subscriptions: Sub1 and Sub2 (production) and Sub3 (development). You need to apply the same Azure Policy assignments and Azure role assignments to Sub1 and Sub2 only, and to any production subscription added later. The solution must minimize administrative effort.

What should you do?

- A. Assign the policies and roles at the Tenant Root Group and exclude Sub3.
- B. Create a resource group that spans Sub1 and Sub2 and assign the policies and roles to it.
- C. Assign the policies and roles to Sub1 and Sub2 separately.
- D. Create a management group, move Sub1 and Sub2 into it, and assign the policies and roles at the management group.

### Q9
You are creating a general-purpose v2 storage account for a reporting application. Requirements:
- Data must remain available for reads **and writes** if one availability zone in the primary region fails.
- During a regional outage, the application must be able to **read** the data from the secondary region **without** waiting for a failover.

Which redundancy option should you choose?

- A. Read-access geo-zone-redundant storage (RA-GZRS)
- B. Geo-zone-redundant storage (GZRS)
- C. Read-access geo-redundant storage (RA-GRS)
- D. Zone-redundant storage (ZRS)

### Q10
You must give a partner time-limited access to blobs in container **c1**. Your security team requires that you can revoke the partner's tokens at any time **without** regenerating the storage account keys.

What should you do?

- A. Generate an account SAS with a one-hour expiry.
- B. Create a stored access policy on c1 and generate a user delegation SAS linked to it.
- C. Create a stored access policy on c1 and generate a service SAS linked to it.
- D. Generate a service SAS signed with key1, and rotate key1 whenever access must be revoked.

### Q11
You plan to configure object replication of block blobs from storage account **st-src** (East US) to storage account **st-dst** (West Europe). Both accounts are general-purpose v2 without hierarchical namespace.

Which **two** settings must be enabled? **Choose two.**

- A. Hierarchical namespace on both accounts
- B. Container soft delete on st-dst
- C. Change feed on st-src
- D. Geo-redundant storage (GRS) on st-src
- E. Blob versioning on st-src and st-dst

### Q12
Storage account st1 is a general-purpose v2 account configured with **ZRS**. You create a lifecycle management rule that moves block blobs to the Archive tier when `daysAfterModificationGreaterThan` is 180. The rule never archives any blob.

What should you do so that blobs can be archived?

- A. Enable last access time tracking on st1.
- B. Enable blob versioning on st1.
- C. Change the default access tier of st1 to Cool.
- D. Use LRS, GRS, or RA-GRS redundancy for the account that holds the blobs.

### Q13
Storage account st1 must be reachable only from virtual machines in **Subnet1** of **VNet1**. Access from the internet must be blocked. The solution must not consume private IP addresses in VNet1 and must minimize cost.

What should you do?

- A. Enable the **Microsoft.Storage** service endpoint on Subnet1. In st1 networking, select **Enabled from selected virtual networks and IP addresses** and add VNet1/Subnet1.
- B. Associate with Subnet1 a network security group that denies outbound traffic to the Internet service tag.
- C. Give the VMs a service SAS token with an IP range restriction instead of the account keys.
- D. Disable **Allow storage account key access** on st1.

### Q14
Your users have hybrid identities synchronized to Microsoft Entra ID. Their Windows 11 devices are Microsoft Entra joined and have **no network line of sight** to the domain controllers. Users must mount an Azure Files SMB share with their Microsoft Entra credentials, without using the storage account key.

Which identity source should you enable on the storage account?

- A. On-premises Active Directory Domain Services authentication
- B. Microsoft Entra Domain Services authentication
- C. Microsoft Entra Kerberos
- D. Anonymous access for the share

### Q15
For storage account st1 you must be able to:
- restore a blob to its earlier content after an application overwrites it;
- recover a container that was deleted in the last 14 days.

Which **two** features should you enable? **Choose two.**

- A. Container soft delete with a 14-day retention period
- B. Soft delete for Azure file shares
- C. A legal hold on each container
- D. Blob versioning
- E. A lifecycle management rule that moves blobs to the Cool tier

### Q16
Every night you copy the folder `D:\exports` from an on-premises server to the container `https://st1.blob.core.windows.net/exports`. Files deleted from the local folder must also be deleted from the container. Only new or changed files should be transferred.

Which AzCopy command should you run (after `azcopy login`)?

- A. `azcopy copy "D:\exports" "https://st1.blob.core.windows.net/exports" --recursive --overwrite=true`
- B. `azcopy sync "D:\exports" "https://st1.blob.core.windows.net/exports" --recursive --delete-destination=true`
- C. `azcopy copy "D:\exports" "https://st1.blob.core.windows.net/exports" --recursive --delete-destination=true`
- D. `azcopy remove "https://st1.blob.core.windows.net/exports" --recursive`, then `azcopy copy` of the whole folder

### Q17
You deploy two identical Windows VMs for a web front end in a region that supports availability zones. The VM layer must have a connectivity SLA of **99.99%**.

How should you deploy the VMs?

- A. In an availability set with two fault domains
- B. As a single VM with Premium SSD disks, plus a second VM kept stopped
- C. In two different availability zones
- D. In a proximity placement group

### Q18
VM1 is running and is not part of an availability set. You must place VM1 in the existing availability set **AS1**. You must keep VM1's data.

What should you do?

- A. Stop VM1 and change its availability set in the Azure portal.
- B. Resize VM1 to a size that AS1 supports.
- C. Redeploy VM1 to a new host.
- D. Delete VM1 but keep its disks, then create a new VM in AS1 that uses the existing OS disk and reattach the data disks.

### Q19 — Ordering
You need to enable **encryption at host** on an existing VM, VM1. The feature has never been used in the subscription.

Which **four** actions should you perform **in sequence**? (Pick four of the six actions and put them in the correct order.)

- A. Deallocate VM1.
- B. Start VM1.
- C. Register the `EncryptionAtHost` feature for the `Microsoft.Compute` resource provider in the subscription.
- D. Create a key vault and enable Azure Disk Encryption on VM1.
- E. Update VM1 to set `securityProfile.encryptionAtHost` to `true`.
- F. Convert VM1's managed disks to Standard HDD.

### Q20
VM1 is one of three VMs in availability set AS1. You need to resize VM1 to a size that is **not available** on the hardware cluster that currently hosts AS1.

What should you do?

- A. Stop (deallocate) all the VMs in AS1, resize VM1, and then start the VMs.
- B. Stop (deallocate) only VM1, resize it, and then start it.
- C. Redeploy VM1, then resize it while it runs.
- D. Move AS1 to another resource group, then resize VM1.

### Q21
You must move VM1, with its disks, network interface, and virtual network configuration, from **West Europe** to **North Europe**. You want a guided process that checks dependencies, lets you test the move, and then commit it.

What should you use?

- A. **Move > Move to another resource group** in the Azure portal
- B. Azure Resource Mover
- C. `az vm redeploy`
- D. Export the resource group template, change the `location` value, and redeploy it

### Q22
For an App Service app, which **two** features require at least the **Standard** tier of the App Service plan? **Choose two.**

- A. Mapping a custom domain name
- B. Deployment slots
- C. Virtual network integration (outbound traffic)
- D. SNI-based TLS/SSL binding for a custom domain
- E. Rule-based autoscale

### Q23
An App Service app has a **staging** slot that connects to a test database and a **production** slot that connects to the production database. After each swap, the production slot must keep using the production connection string.

What should you do?

- A. Enable auto swap on the staging slot.
- B. Use swap with preview.
- C. Route 0% of production traffic to the staging slot.
- D. Mark the connection string as a **Deployment slot setting** in both slots.

### Q24
You need an Azure Container Registry that replicates images to **France Central** and **Germany West Central** and that can be reached through a **private endpoint**. The solution must minimize cost.

Which SKU should you choose?

- A. Basic
- B. Standard
- C. Premium
- D. Standard, with zone redundancy enabled

### Q25
A containerized worker processes messages from an Azure Service Bus queue. Requirements:
- No compute cost when the queue is empty (scale to zero).
- Scale out automatically to at most 30 replicas based on queue length.
- Minimal management overhead.

What should you deploy?

- A. An Azure Container Apps app with a custom scale rule of type `azure-servicebus`, minimum replicas 0, maximum replicas 30
- B. An Azure Container Apps app with an HTTP scale rule, minimum replicas 1, maximum replicas 30
- C. An Azure Container Instances container group with the restart policy set to OnFailure
- D. An App Service plan in the Basic tier with autoscale based on the queue length

### Q26 — Complete the Bicep file
You need to complete the following Bicep file so that:
- deployments accept only `Standard_LRS` or `Standard_ZRS`;
- the storage account name is unique and deterministic for each resource group.

```bicep
@[1]([
  'Standard_LRS'
  'Standard_ZRS'
])
param skuName string = 'Standard_ZRS'
param location string = resourceGroup().location

var storageName = 'st${[2](resourceGroup().id)}'

resource st 'Microsoft.Storage/storageAccounts@2023-05-01' = {
  name: storageName
  location: location
  sku: {
    name: skuName
  }
  kind: 'StorageV2'
}
```

What should you use for [1] and [2]?

- A. [1] `secure` · [2] `uniqueString`
- B. [1] `allowed` · [2] `uniqueString`
- C. [1] `allowed` · [2] `guid`
- D. [1] `description` · [2] `concat`

### Q27
A colleague gives you an ARM template, `azuredeploy.json`. You must convert it to a Bicep file that you will maintain from now on.

Which command should you run?

- A. `az bicep build --file azuredeploy.json`
- B. `az deployment group export --resource-group RG1 --name azuredeploy`
- C. `az bicep publish --file azuredeploy.json`
- D. `az bicep decompile --file azuredeploy.json`

### Q28
VM1 is in **Subnet1** of **VNet1** and has a public IP address. VM2 is in **Subnet2** of the same VNet. Two network security groups apply to VM1:

**NSG-Sub** (associated with Subnet1), inbound custom rules:

| Priority | Name | Port | Protocol | Source | Destination | Action |
|---|---|---|---|---|---|---|
| 100 | Allow-HTTPS | 443 | TCP | Any | Any | Allow |
| 4000 | Deny-All | Any | Any | Any | Any | Deny |

**NSG-Nic** (associated with VM1's network interface), inbound custom rules:

| Priority | Name | Port | Protocol | Source | Destination | Action |
|---|---|---|---|---|---|---|
| 200 | Allow-VNet-HTTPS | 443 | TCP | VirtualNetwork | Any | Allow |
| 300 | Deny-Internet-HTTPS | 443 | TCP | Internet | Any | Deny |

Can an internet client reach VM1 on TCP 443 through the public IP address? Can VM2 reach VM1 on TCP 443?

- A. Internet client: Yes · VM2: Yes
- B. Internet client: Yes · VM2: No
- C. Internet client: No · VM2: Yes
- D. Internet client: No · VM2: No

### Q29
You create a private endpoint for the **blob** service of storage account st1 in **VNet1**. VNet1 is peered with **VNet2**. VMs in both VNets must resolve `st1.blob.core.windows.net` to the private IP address of the private endpoint. The VNets use Azure-provided DNS.

Which **two** actions should you perform? **Choose two.**

- A. Create the private DNS zone `privatelink.blob.core.windows.net` and integrate it with the private endpoint so that it holds the A record for st1.
- B. Create a public DNS zone named `blob.core.windows.net` in Azure DNS.
- C. Enable the Microsoft.Storage service endpoint on the subnets of VNet1 and VNet2.
- D. Link the private DNS zone to VNet1 and VNet2.
- E. Add an entry for st1 to the hosts file on every VM.

### Q30
You need to deploy Azure Bastion in VNet1. Administrators must connect from their workstations by using the **native RDP/SSH client** (`az network bastion rdp` / `az network bastion ssh`). The solution must minimize cost.

Which SKU and subnet configuration should you use?

- A. Standard SKU · subnet named `AzureBastionSubnet` with a /26 or larger prefix
- B. Basic SKU · subnet named `AzureBastionSubnet` with a /26 or larger prefix
- C. Developer SKU · no dedicated subnet
- D. Standard SKU · subnet named `AzureBastionSubnet` with a /29 prefix

### Q31
You create route table RT1 with the route `0.0.0.0/0 → Virtual appliance → 10.0.0.4` and associate it with **Subnet-App**. 10.0.0.4 is the private IP of a third-party firewall VM (NVA) in Subnet-NVA. Packet captures show that traffic from Subnet-App reaches the NVA's network interface but is never forwarded to the internet. The guest OS of the NVA is correctly configured for routing.

What should you do?

- A. Associate RT1 with Subnet-NVA as well.
- B. Enable IP forwarding on the NVA's network interface.
- C. Add a route `0.0.0.0/0 → Internet` to RT1.
- D. Turn on gateway route propagation on RT1.

### Q32
You deploy a **Standard** public load balancer with a load-balancing rule on TCP 80 and an HTTP health probe. Both backend VMs show as **healthy**, but internet clients cannot connect to the front-end IP on port 80. An NSG associated with the backend subnet contains only the default rules.

What should you do?

- A. Set session persistence to **Client IP**.
- B. Replace the load balancer with a Basic SKU load balancer.
- C. Change the health probe protocol to TCP.
- D. Add an inbound rule to the NSG that allows TCP 80 from the Internet service tag.

### Q33
VNet2 is linked to the private DNS zone `corp.internal` with **autoregistration enabled**. You now need the VMs in VNet2 to automatically register their records in the private zone `contoso.internal` instead.

What should you do?

- A. Create a second virtual network link from VNet2 to `contoso.internal` with autoregistration enabled, and keep the existing link unchanged.
- B. Deploy an Azure DNS Private Resolver in VNet2.
- C. Disable autoregistration on the `corp.internal` link, then link VNet2 to `contoso.internal` with autoregistration enabled.
- D. Peer VNet2 with VNet1, which is already a registration VNet for `contoso.internal`.

### Q34
All of the following resources are in **France Central**:
- VM1, an Azure virtual machine
- share1, an Azure Files share
- Disk2, a managed disk that must be protected by operational (snapshot) backups
- container data in a storage account, which must be protected by Azure Blob backup

What is the **minimum** number of vaults you must create to protect all four resources by using Azure Backup?

- A. 1
- B. 2
- C. 3
- D. 4

### Q35 — Ordering
VM1 runs in **West Europe**. You must protect it with Azure Site Recovery to **North Europe**, run a DR drill without affecting production, perform a real failover, and then make sure that VM1 is protected again while it runs in North Europe.

Which **six** actions should you perform **in sequence**? (Pick six of the eight actions and put them in the correct order.)

- A. Run a failover to North Europe.
- B. Create a Recovery Services vault in North Europe.
- C. Commit the failover.
- D. Enable replication for VM1 to North Europe.
- E. Re-protect VM1 (replication from North Europe back to West Europe).
- F. Run a test failover to an isolated virtual network, then clean it up.
- G. Create a Backup vault in West Europe.
- H. Install the MARS agent on VM1.

### Q36
Every Saturday from 22:00 to 02:00, the VMs in resource group **RG-Prod** are patched. During this window, no email or SMS notifications may be sent for alerts on these resources. The alerts must still fire and be visible in the portal. You have 40 alert rules and want minimal administrative effort.

What should you do?

- A. Create an alert processing rule scoped to RG-Prod with the rule type **Suppress notifications** and a recurring weekly schedule.
- B. Create an Automation runbook that disables the 40 alert rules on Saturday at 22:00 and enables them at 02:00.
- C. Remove the action groups from the 40 alert rules during the window.
- D. Create a new action group that has no notifications, and attach it to each alert rule.

### Q37 — Complete the KQL query
You need a query in Log Analytics that lists the computers that have **not sent a heartbeat in the last 15 minutes**.

```kusto
Heartbeat
| [1] LastHeartbeat = max(TimeGenerated) by Computer
| where LastHeartbeat [2] ago(15m)
```

What should you use for [1] and [2]?

- A. [1] `extend` · [2] `<`
- B. [1] `project` · [2] `>`
- C. [1] `summarize` · [2] `>`
- D. [1] `summarize` · [2] `<`

### Q38
You need to collect Windows event logs and performance counters from 50 Azure VMs into a Log Analytics workspace, with a centrally managed configuration.

Which **two** actions should you perform? **Choose two.**

- A. Install the Log Analytics agent (MMA) on each VM.
- B. Create a data collection rule (DCR) that specifies the event logs, the performance counters, and the workspace as the destination, and associate the VMs with it.
- C. Configure a diagnostic setting on each VM resource that sends to the workspace.
- D. Enable boot diagnostics on each VM.
- E. Install the Azure Monitor Agent on each VM.

### Q39
VM1 cannot connect to VM2 on TCP 1433. You suspect a network security group rule. You need to find out whether a packet with this 5-tuple is allowed or denied, and **which rule** is responsible, without installing anything on the VMs.

Which Azure Network Watcher feature should you use?

- A. Next hop
- B. Packet capture
- C. IP flow verify
- D. Connection monitor

### Q40
A business-critical Azure VM must have a recovery point objective (RPO) of **4 hours** by using Azure Backup.

What should you configure?

- A. An **Enhanced** backup policy with an hourly schedule that runs every 4 hours
- B. A **Standard** backup policy with four daily backups
- C. Azure Site Recovery replication to a secondary region
- D. A blob lifecycle management rule that snapshots the VM disks every 4 hours

---

> **Série oui/non n° 1 (Q41 à Q43).** Chaque question présente une solution différente au même problème. Certaines séries ont plus d'une solution correcte, d'autres aucune. Une fois une réponse validée, vous ne pouvez plus y revenir.

**Scenario for Q41–Q43.** You have three virtual networks in the same region:

| VNet | Address space | Peerings |
|---|---|---|
| VNet-Hub | 10.0.0.0/16 | VNet-Spoke1, VNet-Spoke2 |
| VNet-Spoke1 | 10.1.0.0/16 | VNet-Hub |
| VNet-Spoke2 | 10.2.0.0/16 | VNet-Hub |

All peerings are in the **Connected** state with default settings. There is no VPN gateway, firewall, or NVA. VM1 in VNet-Spoke1 cannot communicate with VM2 in VNet-Spoke2. **Goal: VM1 and VM2 must be able to communicate.**

### Q41
Solution: On the peerings of VNet-Hub, you enable **Allow gateway transit**. On the peerings of both spokes, you enable **Use remote virtual network's gateway**.

Does this meet the goal?

- A. Yes
- B. No

### Q42
Solution: You create a virtual network peering between VNet-Spoke1 and VNet-Spoke2 (both directions).

Does this meet the goal?

- A. Yes
- B. No

### Q43
Solution: You enable **Allow forwarded traffic** on all four existing peerings. You make no other changes.

Does this meet the goal?

- A. Yes
- B. No

---

> **Série oui/non n° 2 (Q44 à Q46).** Même consigne : pas de retour en arrière.

**Scenario for Q44–Q46.** Resource group RG1 contains 120 existing resources, and developers add new resources every week. Finance requires that **every resource in RG1, existing and new**, has a tag `CostCenter` whose value equals the value of the `CostCenter` tag of RG1. Resources must not be blocked from deployment.

### Q44
Solution: You add the tag `CostCenter = FIN-042` to RG1.

Does this meet the goal?

- A. Yes
- B. No

### Q45
Solution: You assign the built-in policy **Inherit a tag from the resource group if missing** (Modify effect) at RG1 with the tag name `CostCenter`, and you create a remediation task for the assignment.

Does this meet the goal?

- A. Yes
- B. No

### Q46
Solution: You assign the built-in policy **Require a tag and its value on resources** (Deny effect) at RG1 with `CostCenter = FIN-042`.

Does this meet the goal?

- A. Yes
- B. No

---

### Étude de cas — Litware Analytics (Q47 à Q50)

> Lisez tout le scénario avant de répondre. Pas de retour en arrière après la dernière question de l'étude de cas.

**Overview.** Litware Analytics is a 300-person data consultancy based in Lyon. All Azure resources are in the **France Central** region, in the subscription **Sub-Prod**, linked to the Microsoft Entra tenant **litware.com**.

**Existing environment.**
- **Identity:** all users are cloud-only. The group **DataEng** contains the data engineers.
- **Networking:** VNet-Prod (10.10.0.0/16) has the subnets Web (10.10.1.0/24), Data (10.10.2.0/24), and AzureBastionSubnet (10.10.3.0/26). The Web subnet hosts IIS VMs (WEB01–WEB04); the Data subnet hosts SQL Server VMs (SQL01, SQL02). New web VMs are added several times a month and receive dynamic private IP addresses. One NSG, NSG-Data, is associated with the Data subnet.
- **Storage:** storage account **stlitwareraw** (general-purpose v2, RA-GRS) has a container named **raw** that receives client files, and other containers used by the finance team.
- **App Service:** the client portal **litware-portal** runs in an App Service plan in the **Basic B2** tier with one instance.

**Requirements.**
1. **Data access:** members of DataEng must read, write, and delete blobs in the **raw** container only, by using their Microsoft Entra identity. They must not be able to read the account keys. Follow the principle of least privilege.
2. **Portal:** releases must first be validated in a staging environment and then put into production with no downtime. The portal must scale automatically between **2 and 6 instances** based on CPU usage. Minimize cost.
3. **SQL access:** only the web VMs may connect to the SQL VMs on TCP 1433. The NSG rules must not need to be changed when web VMs are added or their IP addresses change.
4. **Auditor:** an external auditor without an account in litware.com needs read-only access to a single blob, `raw/2026/audit.parquet`, for **7 days**. The security team forbids any token signed with a storage account key.

### Q47
Which role assignment meets requirement 1?

- A. Storage Account Contributor, scoped to stlitwareraw
- B. Storage Blob Data Contributor, scoped to the raw container
- C. Storage Blob Data Owner, scoped to the resource group
- D. Contributor, scoped to the raw container

### Q48
What should you do to meet requirement 2?

- A. Keep the Basic B2 tier, create a staging slot, and configure an autoscale rule from 2 to 6 instances.
- B. Scale up the plan to Premium v3 (P1v3), create a staging slot, and configure autoscale from 2 to 6 instances.
- C. Manually scale out the Basic B2 plan to 6 instances and deploy releases to a second app in the same plan.
- D. Scale up the plan to Standard (S1), create a staging slot, and configure an autoscale rule from 2 to 6 instances.

### Q49
What should you do to meet requirement 3?

- A. Create the application security groups ASG-Web and ASG-SQL, associate the NICs of the web and SQL VMs with them, and add to NSG-Data an inbound rule that allows TCP 1433 from ASG-Web to ASG-SQL with a higher priority (lower number) than a rule that denies TCP 1433 from VirtualNetwork.
- B. Add to NSG-Data an inbound rule that allows TCP 1433 from the VirtualNetwork service tag.
- C. Create a route table for the Data subnet with a route to 10.10.1.0/24 and the next hop type Virtual network.
- D. Add to NSG-Data an inbound rule that allows TCP 1433 from the current private IP addresses of WEB01–WEB04.

### Q50
Which type of access should you give the auditor to meet requirement 4?

- A. An account SAS with read permission and a 7-day expiry
- B. A service SAS linked to a stored access policy on the raw container
- C. A user delegation SAS for the blob, with read permission and a 7-day expiry
- D. Anonymous public read access on the raw container

---

## Corrigé

| Q | Réponse | Domaine | Compétence du guide (courte) |
|---|---|---|---|
| 1 | B | Identités et gouvernance | Rôles Azure vs rôles Entra (élévation d'accès) |
| 2 | A | Identités et gouvernance | Interpréter les attributions d'accès (héritage) |
| 3 | B, D | Identités et gouvernance | Groupes dynamiques et licences |
| 4 | C | Identités et gouvernance | SSPR (licence, réécriture) |
| 5 | D | Identités et gouvernance | Azure Policy (effets) |
| 6 | B | Identités et gouvernance | Verrous de ressources |
| 7 | A, D | Identités et gouvernance | Coûts : budgets et alertes |
| 8 | D | Identités et gouvernance | Management groups |
| 9 | A | Stockage | Redondance du stockage |
| 10 | C | Stockage | SAS et stored access policies |
| 11 | C, E | Stockage | Réplication d'objets |
| 12 | D | Stockage | Niveaux d'accès et cycle de vie |
| 13 | A | Stockage | Pare-feu de stockage et VNet |
| 14 | C | Stockage | Accès par identité à Azure Files |
| 15 | A, D | Stockage | Soft delete et versioning |
| 16 | B | Stockage | AzCopy |
| 17 | C | Compute | Zones de disponibilité vs groupes à haute disponibilité |
| 18 | D | Compute | Groupes à haute disponibilité |
| 19 | C → A → E → B | Compute | Chiffrement au niveau de l'hôte |
| 20 | A | Compute | Tailles de VM |
| 21 | B | Compute | Déplacer une VM vers une autre région |
| 22 | B, E | Compute | Niveaux du plan App Service |
| 23 | D | Compute | Emplacements de déploiement |
| 24 | C | Compute | Azure Container Registry |
| 25 | A | Compute | Container Apps : mise à l'échelle |
| 26 | B | Compute | Modifier un fichier Bicep |
| 27 | D | Compute | Convertir ARM → Bicep |
| 28 | C | Réseau | Règles NSG effectives |
| 29 | A, D | Réseau | Private endpoint + DNS privé |
| 30 | A | Réseau | Azure Bastion |
| 31 | B | Réseau | Routes définies par l'utilisateur |
| 32 | D | Réseau | Dépanner l'équilibrage de charge |
| 33 | C | Réseau | Azure DNS (zones privées) |
| 34 | B | Monitoring et maintenance | Recovery Services vault vs Backup vault |
| 35 | B → D → F → A → C → E | Monitoring et maintenance | Site Recovery : basculement |
| 36 | A | Monitoring et maintenance | Règles de traitement des alertes |
| 37 | D | Monitoring et maintenance | Requêtes KQL |
| 38 | B, E | Monitoring et maintenance | Paramètres de logs (AMA + DCR) |
| 39 | C | Monitoring et maintenance | Network Watcher |
| 40 | A | Monitoring et maintenance | Politique de sauvegarde |
| 41 | B (Non) | Réseau | Peering (transit de passerelle) |
| 42 | A (Oui) | Réseau | Peering de réseaux virtuels |
| 43 | B (Non) | Réseau | Peering (non transitif) |
| 44 | B (Non) | Identités et gouvernance | Tags |
| 45 | A (Oui) | Identités et gouvernance | Azure Policy (Modify + remédiation) |
| 46 | B (Non) | Identités et gouvernance | Azure Policy (Deny) |
| 47 | B | Identités et gouvernance | Rôles intégrés et portée |
| 48 | D | Compute | Plan App Service : slots et mise à l'échelle |
| 49 | A | Réseau | NSG et ASG |
| 50 | C | Stockage | SAS de délégation utilisateur |

## Explications

### Q1 — B
Un Global Administrator n'a **aucun droit Azure RBAC** par défaut : les rôles Entra et les rôles Azure sont deux systèmes distincts. Le bouton « Access management for Azure resources » lui donne le rôle User Access Administrator à la portée racine `/`, d'où il peut tout attribuer. A et D sont des rôles Entra sans effet sur Azure RBAC. C est impossible : sans élévation, User1 n'a aucun droit sur le Tenant Root Group.
https://learn.microsoft.com/en-us/azure/role-based-access-control/elevate-access-global-admin

### Q2 — A
Les attributions RBAC sont **additives** et **héritées** vers le bas. Reader à MG1 donne la lecture sur tout Sub1 ; Virtual Machine Contributor sur RG1 donne la gestion des VM de RG1 (démarrer, redémarrer, redimensionner…). B est faux, car Reader s'applique bien au-delà de RG1. C : Virtual Machine Contributor ne permet pas d'attribuer des rôles (il faut Owner, User Access Administrator ou RBAC Administrator). D : Reader ne permet aucune suppression.
https://learn.microsoft.com/en-us/azure/role-based-access-control/scope-overview

### Q3 — B, D
Groupe à appartenance dynamique (licence P1 requise, que le tenant possède) puis licence attribuée au groupe : les nouveaux commerciaux sont couverts automatiquement. A n'est pas automatique. C est le piège : la licence par groupe **ne gère pas les groupes imbriqués** (seuls les membres de premier niveau reçoivent la licence). E : on ne peut pas attribuer de licence à une unité administrative.
https://learn.microsoft.com/en-us/microsoft-365/admin/manage/manage-group-licenses

### Q4 — C
Pour un utilisateur hybride qui réinitialise son mot de passe avec réécriture (writeback) on-premises, il faut Microsoft Entra ID P1 ou P2 (ou Microsoft 365 Business Premium). Le minimum est donc P1. A (Free) ne permet que le *changement* de mot de passe pour les comptes cloud. B (Business Standard) couvre la réinitialisation cloud, mais pas la réécriture. D fonctionne, mais ce n'est pas le minimum.
https://learn.microsoft.com/en-us/entra/identity/authentication/concept-sspr-licensing

### Q5 — D
**Deny** bloque toute création ou mise à jour non conforme. Les ressources existantes ne sont ni modifiées ni supprimées : elles apparaissent simplement comme non conformes dans le tableau de conformité. A (Audit) signale sans rien bloquer. B : Modify sert aux tags et à quelques propriétés modifiables, pas à changer la taille d'une VM, et une remédiation modifierait les VM existantes. C déploie une ressource associée ; il ne bloque rien.
https://learn.microsoft.com/en-us/azure/governance/policy/concepts/effect-basics

### Q6 — B
Les verrous ne s'appliquent qu'au **plan de contrôle** (management.azure.com). Écrire un blob avec une identité Entra est une opération du plan de données : elle reste permise. A : démarrer ou redémarrer une VM est une requête POST, bloquée par ReadOnly. C : listKeys est un POST, lui aussi bloqué. D : créer un conteneur par le plan de contrôle est bloqué.
https://learn.microsoft.com/en-us/azure/azure-resource-manager/management/lock-resources

### Q7 — A, D
Un budget ne coupe jamais rien de lui-même : il envoie des alertes. Pour agir, on associe à l'alerte un **groupe d'actions** (runbook, Logic App…). C'est possible aux portées abonnement et groupe de ressources, donc ici. B : Advisor émet des recommandations ; il ne surveille pas un seuil de dépense. C et E ne concernent pas les coûts.
https://learn.microsoft.com/en-us/azure/cost-management-billing/costs/tutorial-acm-create-budgets

### Q8 — D
Un management group regroupe des abonnements. Les stratégies et les rôles attribués à ce niveau sont hérités par les abonnements actuels et futurs que l'on y place. A : on peut exclure Sub3 d'une affectation de stratégie, mais pas d'une attribution RBAC. B : un groupe de ressources ne peut pas couvrir plusieurs abonnements. C marche, mais demande plus d'effort et ne couvre pas automatiquement les prochains abonnements.
https://learn.microsoft.com/en-us/azure/governance/management-groups/overview

### Q9 — A
« Panne de zone avec lecture et écriture » impose de la redondance de zone dans la région primaire (ZRS ou GZRS). « Lecture dans la région secondaire sans basculement » impose une option **RA-**. Seul RA-GZRS réunit les deux. B (GZRS) exige un basculement avant de pouvoir lire la région secondaire. C (RA-GRS) est en LRS dans la région primaire, donc ne résiste pas à une panne de zone. D (ZRS) n'a pas de région secondaire.
https://learn.microsoft.com/en-us/azure/storage/common/storage-redundancy

### Q10 — C
Une **stored access policy** ne fonctionne qu'avec une **SAS de service**. Pour révoquer, on supprime ou on modifie la stratégie (5 au maximum par conteneur), sans toucher aux clés. B : une SAS de délégation utilisateur ne peut pas être liée à une stored access policy. A : une SAS de compte est toujours ad hoc ; pour la révoquer avant son expiration, il faut faire tourner la clé. D révoque bien l'accès, mais en régénérant la clé, ce qui est interdit ici.
https://learn.microsoft.com/en-us/azure/storage/common/storage-sas-overview

### Q11 — C, E
Prérequis de la réplication d'objets : **change feed** sur le compte source et **versioning** sur les deux comptes. A est même incompatible : la réplication d'objets n'est pas prise en charge avec l'espace de noms hiérarchique. B et D ne sont pas requis, car la réplication d'objets est indépendante de la redondance.
https://learn.microsoft.com/en-us/azure/storage/blobs/object-replication-overview

### Q12 — D
Le niveau **Archive** n'est pris en charge que sur les comptes LRS, GRS et RA-GRS, pas sur ZRS, GZRS ni RA-GZRS. L'action tierToArchive est donc sans effet sur un compte ZRS. A : le suivi du dernier accès ne sert qu'aux conditions `daysAfterLastAccessTimeGreaterThan`. B et C ne lèvent pas la limitation.
https://learn.microsoft.com/en-us/azure/storage/blobs/access-tiers-overview

### Q13 — A
Le **service endpoint** ne consomme aucune IP privée et ne coûte rien. Le pare-feu du compte limite ensuite l'accès aux sous-réseaux autorisés, et le reste d'internet est refusé. Un private endpoint aurait consommé une IP et coûté plus cher. (Un compte accepte jusqu'à 400 virtual network rules.) B ne protège pas st1 contre les autres clients d'internet. C : une SAS ne bloque pas l'accès réseau. D désactive l'authentification par clé ; ça n'a rien d'un filtrage réseau.
https://learn.microsoft.com/en-us/azure/storage/common/storage-network-security

### Q14 — C
**Microsoft Entra Kerberos** émet les tickets Kerberos depuis Entra ID : c'est fait pour les appareils joints à Entra sans ligne de vue sur un contrôleur de domaine. Il fonctionne pour les identités hybrides et, désormais, pour les identités cloud uniquement. A exige que les clients joignent les contrôleurs de domaine AD DS. B exige que les clients soient joints au domaine Entra Domain Services. D n'existe pas pour SMB. Ensuite, on attribue les rôles « Storage File Data SMB Share … » au niveau du partage.
https://learn.microsoft.com/en-us/azure/storage/files/storage-files-active-directory-overview

### Q15 — A, D
Le **versioning** conserve l'ancienne version à chaque écrasement. Le **soft delete de conteneur** permet de récupérer un conteneur supprimé pendant la durée de rétention (1 à 365 jours). B concerne Azure Files, pas les blobs. C (legal hold) empêche les modifications sans permettre de restaurer. E déplace des données ; elle ne protège rien.
https://learn.microsoft.com/en-us/azure/storage/blobs/soft-delete-container-overview

### Q16 — B
`azcopy sync` ne transfère que les fichiers nouveaux ou modifiés. `--delete-destination=true` supprime de la destination ce qui a disparu de la source. A transfère tout et ne supprime rien. C : `--delete-destination` est une option de `sync`, pas de `copy`. D supprime tout puis recopie tout : coûteux, et le conteneur reste vide pendant l'opération.
https://learn.microsoft.com/en-us/azure/storage/common/storage-ref-azcopy-sync

### Q17 — C
SLA des VM : au moins deux VM réparties dans au moins deux zones de disponibilité = **99,99 %**. Au moins deux VM dans un groupe à haute disponibilité = 99,95 %, d'où A faux. Une seule VM sur SSD Premium = 99,9 %, et une VM arrêtée ne compte pas, d'où B faux. D (groupe de placement de proximité) réduit la latence entre VM ; il n'améliore pas la disponibilité.
https://learn.microsoft.com/en-us/azure/virtual-machines/availability-set-overview

### Q18 — D
On ne peut ajouter une VM à un groupe à haute disponibilité **qu'à sa création**. Il faut donc supprimer la VM en conservant ses disques, puis recréer une VM dans AS1 à partir du disque OS existant. A : l'option n'existe pas, même VM arrêtée. B et C ne changent pas le groupe à haute disponibilité.
https://learn.microsoft.com/en-us/azure/virtual-machines/windows/change-availability-set

### Q19 — C → A → E → B
1) Enregistrer la fonctionnalité `EncryptionAtHost` (`az feature register --namespace Microsoft.Compute --name EncryptionAtHost`) et attendre l'état *Registered*. 2) Libérer la VM (deallocate), obligatoire pour une VM existante. 3) Activer `encryptionAtHost`. 4) Redémarrer la VM. D est le piège : on ne peut pas activer le chiffrement au niveau de l'hôte sur une VM qui a déjà utilisé Azure Disk Encryption (ADE prend fin le 15 septembre 2028). F n'a aucun rapport.
https://learn.microsoft.com/en-us/azure/virtual-machines/linux/disks-enable-host-based-encryption-cli

### Q20 — A
Si la nouvelle taille n'existe pas sur le cluster matériel actuel, il faut libérer la VM. Dans un groupe à haute disponibilité, il faut libérer **toutes** les VM du groupe avant de redimensionner, puis les redémarrer. B ne suffit pas, car le groupe reste attaché au cluster. C et D ne règlent pas la question du matériel.
https://learn.microsoft.com/en-us/azure/virtual-machines/sizes/resize-vm

### Q21 — B
**Azure Resource Mover** déplace des VM et leurs dépendances entre régions : préparation, test, puis validation (commit). A ne change pas la région : un déplacement entre groupes de ressources ou abonnements garde la même région. C redéploie sur un autre hôte de la même région. D ne copie pas les données des disques.
https://learn.microsoft.com/en-us/azure/resource-mover/tutorial-move-region-virtual-machines

### Q22 — B, E
Les **emplacements de déploiement** (5 en Standard, 20 en Premium) et l'**autoscale par règles** commencent au niveau Standard. A : un domaine personnalisé est possible dès le niveau Shared (pas en Free). C : l'intégration VNet est disponible dès Basic. D : les liaisons TLS SNI sont disponibles dès Basic.
https://learn.microsoft.com/en-us/azure/app-service/manage-scale-up

### Q23 — D
Un paramètre marqué **Deployment slot setting** reste attaché à son emplacement et n'est pas échangé lors du swap. A automatise le swap sans régler le problème des paramètres. B permet de valider avant de finaliser, mais les chaînes non marquées sont quand même échangées. C concerne le routage du trafic de test.
https://learn.microsoft.com/en-us/azure/app-service/deploy-staging-slots

### Q24 — C
La **géoréplication** et les **private endpoints** sont réservés au SKU **Premium** d'ACR. Basic et Standard n'offrent ni l'une ni les autres. La redondance de zone, désormais disponible dans tous les SKU, ne remplace pas la géoréplication (D).
https://learn.microsoft.com/en-us/azure/container-registry/container-registry-skus

### Q25 — A
Container Apps gère la mise à l'échelle pilotée par événements (KEDA) : une règle personnalisée `azure-servicebus` avec minimum 0 permet de descendre à zéro instance, et le maximum (configurable jusqu'à 1 000) borne la montée en charge. B : une règle HTTP ne voit pas la file Service Bus, et minimum 1 empêche de descendre à zéro. C : ACI n'a pas d'autoscale natif. D : Basic ne gère pas l'autoscale et ne descend pas à zéro.
https://learn.microsoft.com/en-us/azure/container-apps/scale-app

### Q26 — B
Le décorateur `@allowed([...])` limite les valeurs acceptées. `uniqueString(resourceGroup().id)` renvoie une chaîne de 13 caractères, déterministe pour un groupe de ressources donné : « st » + 13 caractères = 15 caractères, nom valide. A : `@secure()` masque une valeur, il ne restreint rien. C : `guid()` renvoie 36 caractères avec des tirets, invalide pour un nom de compte de stockage. D : `concat` sur l'ID du groupe produirait des « / », invalides eux aussi.
https://learn.microsoft.com/en-us/azure/azure-resource-manager/bicep/parameters

### Q27 — D
`az bicep decompile --file azuredeploy.json` produit `azuredeploy.bicep` (`--force` pour écraser un fichier existant). A fait l'inverse (Bicep → JSON). B exporte le modèle d'un déploiement existant, en JSON. C publie un module dans un registre.
https://learn.microsoft.com/en-us/azure/azure-resource-manager/bicep/decompile

### Q28 — C
En entrée, Azure évalue d'abord le **NSG du sous-réseau**, puis celui de la **carte réseau** ; il faut un Allow dans les deux. Client internet : NSG-Sub l'autorise (règle 100) ; dans NSG-Nic, la règle 200 ne s'applique pas (la source n'est pas VirtualNetwork) et la règle 300 le **refuse**. VM2 : NSG-Sub l'autorise (100), puis NSG-Nic l'autorise (200), car la règle 200 est évaluée avant la 300 et le traitement s'arrête à la première règle qui correspond.
https://learn.microsoft.com/en-us/azure/virtual-network/network-security-group-how-it-works

### Q29 — A, D
Le nom public `st1.blob.core.windows.net` est un CNAME vers `st1.privatelink.blob.core.windows.net`. Une zone DNS privée `privatelink.blob.core.windows.net` qui contient l'enregistrement A, **liée à chaque VNet** qui doit résoudre le nom, renvoie l'IP privée. Le peering ne partage pas les liens de zone : il faut lier VNet2 explicitement. B casserait la résolution de tous les autres comptes. C : un service endpoint n'a rien à voir avec le private endpoint. E n'est pas maintenable.
https://learn.microsoft.com/en-us/azure/private-link/private-endpoint-dns

### Q30 — A
Le client natif (`az network bastion rdp/ssh`) exige le SKU **Standard** ou supérieur, et Standard est le moins cher qui le propose. Bastion se déploie dans un sous-réseau nommé exactement `AzureBastionSubnet`, en /26 ou plus grand. Standard est d'ailleurs le SKU par défaut de *Deploy Bastion* (portail) et de `az network bastion create` sans `--sku`. B : Basic ne propose pas le client natif. C : Developer ne gère ni le client natif ni les VNet appairés. D : /29 est trop petit.
https://learn.microsoft.com/en-us/azure/bastion/bastion-sku-comparison

### Q31 — B
Azure n'accepte qu'une carte réseau transmette un paquet qui ne lui est pas destiné que si l'**IP forwarding** est activé sur la carte réseau de la NVA, en plus de la configuration de l'OS invité. A créerait une boucle (la NVA renverrait le trafic vers elle-même). C annulerait la redirection vers la NVA. D concerne les routes BGP de la passerelle.
https://learn.microsoft.com/en-us/azure/virtual-network/virtual-networks-udr-overview

### Q32 — D
Le load balancer **Standard** est **fermé par défaut** : il faut un NSG qui autorise explicitement le trafic. Les sondes passent parce que la règle par défaut AllowAzureLoadBalancerInBound (65001) les autorise, mais le trafic client, lui, est bloqué par DenyAllInBound (65500). A ne change rien au filtrage. B : le SKU Basic a été retiré le 30 septembre 2025. C : la sonde fonctionne déjà.
https://learn.microsoft.com/en-us/azure/load-balancer/skus

### Q33 — C
Un VNet ne peut avoir l'enregistrement automatique activé que sur **une seule zone privée** (sa zone d'enregistrement), même s'il peut être lié à de nombreuses zones pour la résolution. A échoue pour cette raison. B : un Private Resolver sert à la résolution hybride, il n'enregistre aucun enregistrement. D : le peering n'apporte pas l'enregistrement automatique.
https://learn.microsoft.com/en-us/azure/dns/private-dns-autoregistration

### Q34 — B
**Recovery Services vault** : VM Azure, Azure Files, SQL ou SAP HANA dans une VM, MARS/MABS. **Backup vault** : disques managés, blobs, PostgreSQL, AKS… Comme tout est dans la même région (un coffre protège les ressources de sa région), il faut un Recovery Services vault pour VM1 et share1, et un Backup vault pour Disk2 et les blobs, soit 2 coffres.
https://learn.microsoft.com/en-us/azure/backup/backup-azure-backup-faq

### Q35 — B → D → F → A → C → E
1) Créer le Recovery Services vault dans une région autre que la source (ici la cible, North Europe). 2) Activer la réplication. 3) Faire un test de basculement dans un VNet isolé, puis le nettoyer. 4) Faire le vrai basculement. 5) Le valider (commit), ce qui supprime les points de récupération. 6) Faire un re-protect pour répliquer North Europe → West Europe. G : le Backup vault sert à Azure Backup, pas à ASR. H : MARS sert à la sauvegarde de fichiers, pas à la réplication Azure vers Azure.
https://learn.microsoft.com/en-us/azure/site-recovery/azure-to-azure-tutorial-failover-failback

### Q36 — A
Une **alert processing rule** de type *Suppress notifications*, avec une planification récurrente, retire les groupes d'actions pendant la fenêtre. Les alertes se déclenchent toujours et restent visibles. B et C empêchent les alertes ou demandent un effort récurrent. D ne supprime pas les groupes d'actions déjà attachés et oblige à modifier 40 règles.
https://learn.microsoft.com/en-us/azure/azure-monitor/alerts/alerts-processing-rules

### Q37 — D
`summarize max(TimeGenerated) by Computer` donne le dernier heartbeat de chaque machine. `< ago(15m)` garde celles dont le dernier signal date de **plus** de 15 minutes. `>` ferait l'inverse : il garderait les machines saines. `extend` et `project` ne permettent pas d'agréger `by Computer`. Si cette requête alimente une log search alert, la fenêtre d'évaluation doit être plus longue que le seuil de 15 min, sinon la machine muette n'apparaît plus dans les résultats (Microsoft recommande plutôt une metric alert sur Heartbeat).
https://learn.microsoft.com/en-us/kusto/query/summarize-operator

### Q38 — B, E
L'**Azure Monitor Agent** (AMA) collecte les données invitées selon une **data collection rule** (DCR), gérée de façon centralisée et associée aux VM. A : l'agent Log Analytics (MMA) a été retiré le 31 août 2024. C : un paramètre de diagnostic sur la ressource VM ne collecte pas les journaux de l'OS invité. D sert au dépannage du démarrage.
https://learn.microsoft.com/en-us/azure/azure-monitor/agents/azure-monitor-agent-overview

### Q39 — C
**IP flow verify** teste un 5-tuple (IP et ports source et destination, protocole) et renvoie Allow ou Deny avec le **nom de la règle NSG** responsable. A indique le prochain saut de routage. B capture les paquets, mais n'identifie pas la règle. D surveille la connectivité dans la durée.
https://learn.microsoft.com/en-us/azure/network-watcher/ip-flow-verify-overview

### Q40 — A
Seule la politique **Enhanced** permet plusieurs sauvegardes par jour : planification « hourly » toutes les 4, 6, 8, 12 ou 24 h, donc un RPO de 4 h au minimum. Enhanced est aussi obligatoire pour Premium SSD v2 et Ultra Disk, et c'est la politique d'une VM Trusted Launch protégée depuis le portail (Standard n'est possible qu'en CLI ≥ 2.73, PowerShell Az ≥ 14 ou REST ≥ 2025-01-01). B : la politique Standard ne fait qu'une sauvegarde par jour. C : ASR, c'est de la réplication pour la reprise d'activité ; ce n'est pas Azure Backup. D : la gestion du cycle de vie ne s'applique qu'aux blobs.
https://learn.microsoft.com/en-us/azure/backup/backup-azure-vms-enhanced-policy

### Q41 — B (Non)
Le transit de passerelle permet aux spokes d'utiliser la **passerelle VPN ou ExpressRoute** du hub. Ici, il n'y en a aucune, et le transit de passerelle ne fait de toute façon pas transiter le trafic spoke à spoke. Le peering reste **non transitif**.
https://learn.microsoft.com/en-us/azure/virtual-network/virtual-network-peering-overview

### Q42 — A (Oui)
Un peering direct entre Spoke1 et Spoke2 (les espaces d'adresses ne se chevauchent pas) établit la connectivité. C'est la solution la plus simple quand on n'a pas besoin d'inspecter le trafic dans le hub.
https://learn.microsoft.com/en-us/azure/virtual-network/virtual-network-peering-overview

### Q43 — B (Non)
« Allow forwarded traffic » autorise seulement l'entrée du trafic **relayé par une NVA** du VNet distant. Sans NVA ni Azure Firewall dans le hub, et sans UDR dans les spokes, personne ne relaie quoi que ce soit : le peering reste non transitif.
https://learn.microsoft.com/en-us/azure/virtual-network/virtual-network-peering-overview

### Q44 — B (Non)
Les ressources **n'héritent pas** des tags de leur groupe de ressources. (L'« héritage de tags » de Cost Management ne concerne que les données de coût ; il ne pose pas de tags sur les ressources.)
https://learn.microsoft.com/en-us/azure/azure-resource-manager/management/tag-resources

### Q45 — A (Oui)
L'effet **Modify** ajoute le tag aux nouvelles ressources au moment de leur création ou mise à jour. La **tâche de remédiation**, exécutée avec l'identité managée de l'affectation, corrige les 120 ressources existantes. Rien n'est bloqué.
https://learn.microsoft.com/en-us/azure/azure-resource-manager/management/tag-policies

### Q46 — B (Non)
**Deny** bloque les déploiements sans le tag, ce qui contredit « ne pas bloquer ». Il ne corrige pas les ressources existantes, et la valeur est codée en dur au lieu d'être reprise du groupe de ressources.
https://learn.microsoft.com/en-us/azure/governance/policy/concepts/effect-basics

### Q47 — B
**Storage Blob Data Contributor** donne la lecture, l'écriture et la suppression des blobs dans le plan de données, avec une identité Entra. La **portée conteneur** limite l'accès à raw. A et D sont des rôles du plan de contrôle : ils permettent de lister les clés, et D n'a pas d'action de données. C est trop large, à la fois par la portée (tout le groupe de ressources) et par le rôle (Owner gère aussi les ACL POSIX).
https://learn.microsoft.com/en-us/azure/role-based-access-control/built-in-roles

### Q48 — D
Les slots (validation puis swap sans interruption) et l'autoscale par règles exigent **au moins Standard**, et S1 va jusqu'à 10 instances. A : Basic n'a ni slots ni autoscale. B fonctionne, mais coûte plus cher. C : Basic plafonne à 3 instances, et une mise à l'échelle manuelle ne répond pas à l'exigence.
https://learn.microsoft.com/en-us/azure/app-service/manage-scale-up

### Q49 — A
Les **ASG** désignent des groupes de cartes réseau par leur rôle : on ajoute simplement la carte d'une nouvelle VM web à ASG-Web, sans toucher aux règles. La règle de refus explicite est nécessaire, car la règle par défaut AllowVNetInBound (65000) autorise tout le trafic interne au VNet. Toutes les cartes d'un ASG doivent être dans le même VNet, et une règle accepte jusqu'à 10 ASG en source ou en destination. B autorise tout le VNet. C n'est pas un filtrage. D dépend des IP, ce qui est contraire à l'exigence.
https://learn.microsoft.com/en-us/azure/virtual-network/application-security-groups

### Q50 — C
La **SAS de délégation utilisateur** est signée avec une clé de délégation obtenue via Entra ID, et non avec une clé de compte. Sa durée maximale est de 7 jours, ce qui convient ici. Elle couvre Blob/ADLS (et Queue, Table, Files avec une version de signature ≥ 2025-07-05). L'auditeur n'a pas besoin de compte dans le tenant : il suffit de lui transmettre l'URL. A et B sont signées avec la clé du compte. D expose tout le conteneur à tout le monde.
https://learn.microsoft.com/en-us/rest/api/storageservices/create-user-delegation-sas

## Barème par domaine

| Domaine | Questions | Nombre | Score (bonnes réponses / nombre) |
|---|---|---|---|
| Identités et gouvernance | Q1–Q8, Q44–Q46, Q47 | 12 | … / 12 |
| Stockage | Q9–Q16, Q50 | 9 | … / 9 |
| Compute | Q17–Q27, Q48 | 12 | … / 12 |
| Réseau virtuel | Q28–Q33, Q41–Q43, Q49 | 10 | … / 10 |
| Monitoring et maintenance | Q34–Q40 | 7 | … / 7 |
| **Total** | | **50** | **… / 50 (… %)** |
