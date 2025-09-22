# Logs directory for Azure VMSS Telegram Bot

This directory contains application logs:

- `bot.log` - Main application log
- `bot.log.1`, `bot.log.2`, etc. - Rotated log files

Log files are automatically rotated when they exceed 10MB, keeping up to 5 backup files.

## Log Levels

- **INFO**: General application flow information
- **WARNING**: Potentially harmful situations
- **ERROR**: Error events but application continues
- **DEBUG**: Detailed information for debugging (when enabled)

## Configuration

Logging is configured in `utils/logger_config.py` and can be customized:

- Log level
- File rotation settings
- Log format
- Console vs file output
