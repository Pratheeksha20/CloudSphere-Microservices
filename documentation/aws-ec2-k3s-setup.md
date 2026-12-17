# CloudSphere – AWS EC2 & K3s Setup Guide

This guide walks through preparing an AWS EC2 virtual machine and installing **K3s** (lightweight Kubernetes) to host CloudSphere's 12 microservices. Do **not** deploy the CloudSphere YAML manifests until your EC2 instance and K3s cluster are verified.

---

## 1. Launch an AWS EC2 Instance (Recommended Configuration)

Open the **AWS Management Console → EC2 → Launch instance** and configure:

- **Name**: `cloudsphere-k3s-node`
- **OS / AMI**: **Ubuntu Server 24.04 LTS (HVM), SSD Volume Type** (`64-bit x86`)
  - Long-term support, modern kernel, and clean compatibility with K3s and `containerd`.
- **Instance type**: **`t3.large`** (2 vCPU, 8 GiB RAM)
  - Comfortable headroom for K3s, Traefik Ingress, system pods, and all 14 CloudSphere pods (`user-service` × 3 + 11 other services).
- **Storage**: **30 GiB `gp3`** EBS root volume
  - Provides plenty of space for Ubuntu, K3s, and cached container images.

---

## 2. Create an EC2 Key Pair Securely

In the **Key pair (login)** section:

1. Click **Create new key pair**.
2. Name it `cloudsphere-ec2-key`.
3. Choose **RSA** (or **ED25519**) and format **`.pem`** (works natively with Windows 10/11 OpenSSH).
4. Download the `.pem` file and store it in a private folder outside the project (for example, `C:\Users\<YourUsername>\.ssh\cloudsphere-ec2-key.pem`).
5. **Security rules**:
   - Never commit `.pem` files to Git or place them inside the `CloudSphere` repository.
   - Never share your private `.pem` key or AWS access keys.

---

## 3. Configure Security Group Firewall Rules

In **Network settings → Firewall (security groups)**, create a security group (`cloudsphere-sg`) with **only** these inbound rules:

| Type | Protocol | Port | Source | Why |
|---|---|---|---|---|
| **SSH** | TCP | `22` | **My IP** | Allows only your current IP address to log into the server. |
| **HTTP** | TCP | `80` | **Anywhere (`0.0.0.0/0`)** | Allows public web/API requests to reach Traefik Ingress. |
| **HTTPS** | TCP | `443` | **Anywhere (`0.0.0.0/0`)** | Allows encrypted HTTPS traffic if TLS is enabled later. |

> **Important Security Note:** Do **NOT** open Kubernetes API port **`6443`** publicly. Keeping `6443` closed to the internet protects cluster administration; you will run `kubectl` directly inside your SSH session.

---

## 4. Connect to EC2 from Windows via SSH

First, lock down permissions on your `.pem` file in Windows PowerShell so OpenSSH accepts it (replace `<YourUsername>` with your Windows username):

```powershell
# Remove inherited permissions and grant read-only access only to your Windows user
icacls "C:\Users\<YourUsername>\.ssh\cloudsphere-ec2-key.pem" /inheritance:r
icacls "C:\Users\<YourUsername>\.ssh\cloudsphere-ec2-key.pem" /grant:r "$env:USERNAME`:R"
```

Next, connect to the EC2 instance using its **Public IPv4 address** from the AWS EC2 console:

```powershell
ssh -i "C:\Users\<YourUsername>\.ssh\cloudsphere-ec2-key.pem" ubuntu@<EC2_PUBLIC_IP>
```

- `-i` points SSH to your private key file.
- `ubuntu` is the default login username for Ubuntu Server AMIs.
- Type `yes` if prompted to trust the host fingerprint on first login.

---

## 5. Update Ubuntu

Once logged into the EC2 terminal, refresh package listings and install security/system updates:

```bash
sudo apt update && sudo apt upgrade -y
```

- `sudo apt update`: Downloads the latest package index from Ubuntu repositories.
- `sudo apt upgrade -y`: Installs available updates automatically (`-y` confirms prompts).

---

## 6. Install K3s (Official Installer)

Run the official K3s installation script:

```bash
curl -sfL https://get.k3s.io | sh -
```

- `curl -sfL https://get.k3s.io`: Fetches the official K3s install script silently (`-s`), failing on HTTP errors (`-f`) and following redirects (`-L`).
- `| sh -`: Executes the installer, setting up a single-node Kubernetes cluster, `containerd`, `kubectl`, CoreDNS, and **Traefik Ingress Controller** automatically as a `systemd` service.

---

## 7. Verify K3s Installation, Nodes, System Pods & Traefik

1. **Check the K3s service is active**:
   ```bash
   sudo systemctl status k3s --no-pager
   ```
   Look for `Active: active (running)`. Press `q` if paged.

2. **Check the Kubernetes node is `Ready`**:
   ```bash
   sudo k3s kubectl get nodes
   ```
   Your EC2 host should appear with status `Ready`.

3. **Check all system pods are running**:
   ```bash
   sudo k3s kubectl get pods -A
   ```
   You should see `coredns`, `local-path-provisioner`, `metrics-server`, and `traefik` in `kube-system` with status `Running` (or `Completed` for Helm install jobs).

4. **Check specifically that Traefik is running**:
   ```bash
   sudo k3s kubectl get pods -n kube-system | grep traefik
   sudo k3s kubectl get svc -n kube-system traefik
   ```
   - The `traefik` pod should show `1/1 Running`.
   - The `traefik` `LoadBalancer` service listens on ports `80` and `443` via K3s's built-in ServiceLB (`svclb-traefik`), routing external HTTP traffic to your Ingress rules.

---

## 8. How K3s Pulls Public Docker Hub Images

K3s bundles **`containerd`** as its container runtime—you do **not** need to install Docker Engine on the EC2 instance.

- Because all 12 images (`pratheekshac20/cloudsphere-*:latest`) are **public** repositories on Docker Hub, `containerd` automatically pulls them over HTTPS from `docker.io` when Kubernetes creates the pods.
- No Docker Hub login or `imagePullSecrets` is required on the EC2 instance for public images.

---

## 9. Copy or Clone CloudSphere onto EC2

Choose either option once you are ready to bring the Kubernetes manifests onto the EC2 node:

### Option A: Copy `kubernetes/` directly from Windows (no GitHub push needed)
Run this from **Windows PowerShell** (not inside the SSH session):

```powershell
scp -i "C:\Users\<YourUsername>\.ssh\cloudsphere-ec2-key.pem" -r "c:\Users\prath\Downloads\CloudSphere\kubernetes" ubuntu@<EC2_PUBLIC_IP>:~/cloudsphere-k8s
```
- `scp -r` securely copies the local `kubernetes` folder over SSH to `/home/ubuntu/cloudsphere-k8s` on EC2.

### Option B: Clone from GitHub (if you push the project to GitHub first)
Run this **inside the EC2 SSH session**:

```bash
git clone https://github.com/<YOUR_GITHUB_USERNAME>/CloudSphere.git
cd CloudSphere
```
- Downloads the full repository onto your EC2 instance so `kubernetes/` is available at `~/CloudSphere/kubernetes`.

---

## Next Step (Waiting for Your Confirmation)

Once you have launched the EC2 instance, connected via SSH, installed K3s, and verified that the node and Traefik are running, let me know and we can proceed with deploying the CloudSphere manifests.
