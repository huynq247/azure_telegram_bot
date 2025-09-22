#!/bin/bash
# Heavy CPU stress test script for Azure VMSS

echo "🔥 Starting Heavy CPU Stress Test..."

# Method 1: CPU intensive calculation
stress_cpu() {
    echo "Starting CPU stress on all cores..."
    for i in $(seq 1 $(nproc)); do
        (
            echo "Starting stress worker $i"
            while true; do
                # Heavy mathematical operations
                openssl speed -multi $(nproc) >/dev/null 2>&1 &
                dd if=/dev/zero bs=1M count=1024 | md5sum >/dev/null 2>&1
                sleep 0.1
            done
        ) &
    done
    
    echo "CPU stress started on $(nproc) cores"
}

# Method 2: Memory + CPU stress
stress_memory_cpu() {
    echo "Starting Memory + CPU stress..."
    
    # Allocate memory (80% of available RAM)
    TOTAL_RAM=$(free -m | awk 'NR==2{printf "%.0f", $2*0.8}')
    echo "Allocating ${TOTAL_RAM}MB of RAM..."
    
    # CPU + Memory stress
    (
        while true; do
            # Memory allocation
            head -c ${TOTAL_RAM}M </dev/urandom | tail &
            
            # CPU intensive work
            for i in {1..4}; do
                (while true; do echo $RANDOM | md5sum; done) &
            done
            
            sleep 5
            pkill -f "tail|md5sum"
            sleep 1
        done
    ) &
}

# Method 3: I/O stress
stress_io() {
    echo "Starting I/O stress..."
    
    # Disk I/O stress
    for i in {1..4}; do
        (
            while true; do
                dd if=/dev/zero of=/tmp/stress_file_$i bs=1M count=100 2>/dev/null
                dd if=/tmp/stress_file_$i of=/dev/null bs=1M 2>/dev/null
                rm -f /tmp/stress_file_$i
            done
        ) &
    done
}

# Install stress tools if needed
install_stress_tools() {
    echo "Installing stress testing tools..."
    sudo apt-get update -y
    sudo apt-get install -y stress-ng htop
}

# Main stress test function
run_comprehensive_stress() {
    local duration=${1:-300}  # Default 5 minutes
    
    echo "🚀 Running comprehensive stress test for $duration seconds"
    echo "📊 Monitoring with: htop (in another terminal)"
    
    # Start all stress methods
    stress_cpu
    sleep 2
    stress_memory_cpu  
    sleep 2
    stress_io
    
    echo "⏰ Stress test running... will stop in $duration seconds"
    echo "🔴 To stop manually: pkill -f 'stress|dd|md5sum|tail'"
    
    # Run for specified duration
    sleep $duration
    
    # Stop all stress processes
    echo "🛑 Stopping stress test..."
    pkill -f "stress|dd|md5sum|tail|openssl"
    
    echo "✅ Stress test completed!"
    echo "📈 Check Azure Monitor for CPU metrics"
}

# Usage examples:
case "${1:-help}" in
    "cpu")
        stress_cpu
        sleep ${2:-300}
        pkill -f "stress|openssl|md5sum"
        ;;
    "memory")
        stress_memory_cpu
        sleep ${2:-300}
        pkill -f "tail|md5sum"
        ;;
    "io")
        stress_io
        sleep ${2:-300}
        pkill -f "dd"
        ;;
    "all")
        run_comprehensive_stress ${2:-300}
        ;;
    "install")
        install_stress_tools
        ;;
    "help"|*)
        echo "Usage: $0 [cpu|memory|io|all|install] [duration_seconds]"
        echo "Examples:"
        echo "  $0 cpu 300        # CPU stress for 5 minutes"
        echo "  $0 all 600        # Full stress for 10 minutes"
        echo "  $0 install        # Install stress tools"
        ;;
esac
