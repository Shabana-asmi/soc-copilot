<!-- rag/docs/playbooks.md: short response playbooks, one section per attack type -->
# SOC Response Playbooks

## Attack: Reconnaissance
What it is: an attacker scans the network to find open ports, services and weak systems before attacking.
Signs: many connections to different ports or hosts in a short time, small packets, very short connections.
MITRE ATT&CK: Active Scanning (T1595), Network Service Discovery (T1046).
Response: 1) Identify the scanning source IP. 2) Block or rate-limit it at the firewall. 3) Check which ports were found open and close unneeded ones. 4) Watch the same source for follow-up attacks.

## Attack: DoS (Denial of Service)
What it is: flooding a server or network with traffic so real users cannot use it.
Signs: very high packet rate, many connections from few sources, server slow or down.
MITRE ATT&CK: Network Denial of Service (T1498), Endpoint Denial of Service (T1499).
Response: 1) Rate-limit and block the sources. 2) Turn on traffic filtering at the network edge. 3) Scale up or move traffic to a protection service. 4) Tell the network team and keep logs.

## Attack: Exploits
What it is: using a software weakness to break into a system or run the attacker's code.
Signs: unusual requests to a service, crashes or errors in an application, new processes after a connection.
MITRE ATT&CK: Exploit Public-Facing Application (T1190), Exploitation for Client Execution (T1203).
Response: 1) Isolate the affected host. 2) Patch the vulnerable software. 3) Check for new accounts or files. 4) Review logs to see what the attacker did.

## Attack: Fuzzers
What it is: sending random or broken data to a program to find bugs that can be attacked later.
Signs: many malformed requests, unusual packet sizes, repeated errors on one service.
MITRE ATT&CK: related to Vulnerability Scanning (T1595.002).
Response: 1) Block the source IP. 2) Check the targeted service for crashes. 3) Make sure the service is patched. 4) Add input validation rules.

## Attack: Backdoor
What it is: a hidden way for an attacker to get back into a system later without logging in normally.
Signs: unexpected open ports, outgoing connections to unknown hosts, new services or scheduled tasks.
MITRE ATT&CK: related to Server Software Component (T1505) and Remote Access Software (T1219).
Response: 1) Isolate the host. 2) Find and remove the hidden service or account. 3) Change passwords and keys. 4) Rebuild the system from a clean copy if needed.

## Attack: Shellcode
What it is: a small piece of code used after an exploit to give the attacker control of a machine.
Signs: unusual command execution after a network connection, strange memory or process activity.
MITRE ATT&CK: Command and Scripting Interpreter (T1059).
Response: 1) Isolate the host immediately. 2) Collect memory and logs for investigation. 3) Find the exploit that was used and patch it. 4) Reset credentials used on the host.

## Attack: Worms
What it is: self-spreading malware that copies itself from one machine to others over the network.
Signs: the same unusual traffic from many internal hosts, fast growth in connections between machines.
MITRE ATT&CK: Exploitation of Remote Services (T1210).
Response: 1) Cut off the infected network segment. 2) Block the spreading ports. 3) Patch the weakness the worm uses. 4) Clean each infected host before reconnecting.

## Attack: Analysis
What it is: probing and studying a target, such as port scans, spam or web probing, to prepare an attack.
Signs: repeated probing of services, unusual requests to web applications, scanning patterns.
MITRE ATT&CK: Active Scanning (T1595), Network Service Discovery (T1046).
Response: 1) Log and block the probing source.    2) Review exposed services. 3) Raise monitoring on the targeted systems.

## Attack: Generic
What it is: attacks that work against many kinds of systems, not one specific product.
Signs: repeated similar attack patterns across different hosts, matches in intrusion detection signatures.
MITRE ATT&CK: no single technique; it depends on the attack used.
Response: 1) Check which signature or rule fired. 2) Block the source. 3) Confirm affected systems are patched. 4) Escalate if the same pattern continues.

## Attack: Brute Force
What it is: guessing many passwords until one works.
Signs: many failed logins in a short time, usually from one IP address.
MITRE ATT&CK: Brute Force (T1110).
Response: 1) Block the source IP. 2) Lock the account for a while. 3) Make the user change the password. 4) Check whether any login succeeded and turn on multi-factor login.