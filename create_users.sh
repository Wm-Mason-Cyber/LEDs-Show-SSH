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
