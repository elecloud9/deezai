# The lab web server
It answers on port 443 only. Requests for /wp-login.php or paths with ../ are scanners looking for weak spots: we don't run WordPress, so these are noise unless they succeed (status 200).
