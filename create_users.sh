#!/bin/bash

# Read the file line by line
while IFS= read -r fullname; do
    # Skip empty lines
    [[ -z "$fullname" ]] && continue

    # Convert full name to lowercase and remove spaces for the username
    username=$(echo "$fullname" | tr '[:upper:]' '[:lower:]' | tr -d ' ')

    # Create the password by adding 'pass' to the username
    password="${username}pass"

    # Create user and add to hardware groups (gpio, i2c, spi)
    useradd -m -s /bin/bash -G gpio,i2c,spi -c "$fullname" "$username"

    # Set the simple password
    echo "$username:$password" | chpasswd

    echo "Created: $username (Password: $password)"
done < students.csv