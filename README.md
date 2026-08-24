# LEDs to Show SSH
LEDs on a Raspberry Pi setup in the room that make SSH connections visual and real. 
Allow students to control LEDs that are attached to the Raspberry Pi. This will show they are connected to a different computer with SSH. Go further by showing the SSH logs./

-----

To give the students access to gpiozero without giving them administrator (sudo) privileges, you need to add them to the correct hardware system groups.

## Step 0: System Setup (Run Once)
Before running the student script, make sure the gpiozero library and system permissions are set up globally on the machine. Run these commands as an administrator:

   1. Install Python and GPIO Zero system-wide:
```   
   sudo apt update
   sudo apt install python3-pip python3-gpiozero -y
```
   2. Verify hardware permissions:
   Standard Linux systems (like Raspberry Pi OS) automatically create the gpio group. If your specific Linux distribution does not have it, the script will show an error.

To let students run the script without changing it, you can move the script to a central folder, protect its permissions, and create a shortcut (symbolic link) in each student's home directory.
Because you are using Raspberry Pi OS, the hardware groups (gpio, i2c, spi) in the previous script will work perfectly out of the box.

## Step 1: Centralize and Protect the Script
Instead of keeping the master script in a single student's directory, move it to a shared system directory like /usr/local/bin/. This makes it accessible to everyone but editable only by you.
Run these commands as administrator (sudo) to set it up:

   1. Move the script to the global folder:
```
   sudo mv /home/student/ledctl.py /usr/local/bin/ledctl.py
```
   2. Change ownership to root:
```   
   sudo chown root:root /usr/local/bin/ledctl.py
```
   3. Set permissions (Read/Execute for everyone, Write only for root):
```   
   sudo chmod 755 /usr/local/bin/ledctl.py
```   
   
## Step 2: Update Your Account Creation Script
This final version of the script creates the student, assigns them to the hardware groups, and drops a un-editable shortcut link directly into their new home directory.

You'll need a file called `students.csv` that contains students' names and more info, one per line:
```csv
username,password,first_name,last_name,period,student_id,grade_level
bsimpson,bartpass,Bart,Simpson,3,767676,11
spongebob,spongepass,Spondebob,Squarepants,4,123456,12
patrick,patpass,Patrick,Star,4,456789,11
sandy,sandypass,Sandy,Cheeks,4,789012,10
ash33,pikachu,Ash,Ketchum,5,424242,11
misty,squirtle,Misty,Waters,5,444444,11
brock,geodude,Brock,Rock,5,222222,11
```

The following script will prep the user accounts on the Raspberry Pi. 
```bash
#!/bin/bash

# Clear or initialize log file
> student_logins.txt

echo "========================================" >> student_logins.txt
echo "    STUDENT SSH LOGIN CREDENTIALS       " >> student_logins.txt
echo "========================================" >> student_logins.txt
echo "" >> student_logins.txt

# Read students.csv using comma delimiter, skipping the header line
{
    read -r # Skip CSV header
    while IFS=',' read -r username password first_name last_name period student_id grade_level; do
        # Skip empty lines
        [[ -z "$username" ]] && continue

        fullname="$first_name $last_name"

        # 1. Create user with full name and assign to gpio, i2c, spi groups
        useradd -m -s /bin/bash -G gpio,i2c,spi -c "$fullname" "$username"

        # 2. Set password from the CSV file
        echo "$username:$password" | chpasswd

        # 3. Create shortcut link to ledctl.py in student home directory
        ln -s /usr/local/bin/ledctl.py /home/"$username"/ledctl.py

        # 4. Save login details to output log
        echo "$fullname (Period $period) -> Username: $username | Password: $password" >> student_logins.txt

        echo "Created: $username"
    done
} < students.csv

echo "" >> student_logins.txt
echo "Done! All logins saved to student_logins.txt"

```
## How this works for the students
When a student logs in via SSH, they will see ledctl.py right in their home folder.

* They can run it using: `python3 ledctl.py`
* If they try to modify or delete it, the system will say "Permission denied".

----

To show your students live connection updates, you can use the built-in Linux logging system. Raspberry Pi OS tracks all SSH connection attempts automatically.
You can display these connections in real time on your screen while they log in.
## The Live Command to Run
Open a terminal window on the Raspberry Pi as an administrator and run this command:
```bash
sudo tail -f /var/log/auth.log | grep sshd
```
## How to Read the Output
The -f flag tells the terminal to "follow" the file, meaning it will sit open and print new lines the exact millisecond they happen.
When a student connects, you and the class will see lines appear live on the screen:

* When they log in successfully:
```shell
Accepted password for jerry from 192.168.1.50 port 54321 ssh2
```
(This tells you the username jerry successfully connected from the computer at IP address 192.168.1.50)
* When they type the wrong password:
```shell
Failed password for jerry from 192.168.1.50 port 54321 ssh2
```
* When they close their connection:
```shell
Received disconnect from 192.168.1.50 port 54321:11: user request
Disconnected from user jerry 192.168.1.50 port 54321
```

## Teach them about who and last
Aside from watching the live log, you can show them two other simple commands to prove the Pi is always keeping track:

   1. `who`
   Type `who` into the terminal. It instantly displays a list of every single user currently logged into the Pi right at that second, along with their IP address and the time they arrived.
   2. `last`
   Type `last` into the terminal. It shows a historical history scroll of everyone who has logged in since the Pi was turned on, including when they logged out.
