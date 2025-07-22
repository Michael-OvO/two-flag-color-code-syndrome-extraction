import stim
from typing import List, Dict, Tuple, Optional
import itertools
from d5_2_flag_3_flag_exp import *
import json
import time
import os
from concurrent.futures import ProcessPoolExecutor, as_completed
import multiprocessing
import gc
import psutil
import signal
import sys
import platform
from contextlib import contextmanager
import logging
from datetime import datetime

# 设置日志
logging.basicConfig(
    level=logging.INFO,
    format='%(asctime)s - %(levelname)s - %(message)s',
    handlers=[
        logging.FileHandler('d5_analysis.log'),
        logging.StreamHandler(sys.stdout)
    ]
)

class ResourceMonitor:
    """监控系统资源使用情况"""
    def __init__(self):
        self.process = psutil.Process()
        
    def get_memory_usage(self):
        """获取当前内存使用情况（MB）"""
        return self.process.memory_info().rss / 1024 / 1024
    
    def get_cpu_percent(self):
        """获取CPU使用率"""
        return self.process.cpu_percent(interval=1)
    
    def check_resources(self, max_memory_mb=8000):
        """检查资源使用是否超限"""
        memory_mb = self.get_memory_usage()
        if memory_mb > max_memory_mb:
            logging.warning(f"Memory usage high: {memory_mb:.1f} MB")
            return False
        return True

@contextmanager
def timeout(seconds):
    """为函数调用设置超时（跨平台兼容）"""
    if platform.system() == "Windows":
        # On Windows, we'll rely on the ProcessPoolExecutor timeout instead
        # This context manager becomes a no-op on Windows
        try:
            yield
        finally:
            pass
    else:
        # Unix/Linux systems can use SIGALRM
        def signal_handler(signum, frame):
            raise TimeoutError("Timed out!")
        
        signal.signal(signal.SIGALRM, signal_handler)
        signal.alarm(seconds)
        try:
            yield
        finally:
            signal.alarm(0)

def measure_weight8_stabilizer_comprehensive(
    circuit: stim.Circuit, 
    data_qubits: List[int], 
    ancilla: int, 
    flag1: int, 
    flag2: int,
    gate_error_rate: float, 
    measurement_error_rate: float,
    stabilizer_type: str = 'X',
    flag_positions: List[int] = [1, 5, 3, 7],
    cnot_ordering: List[int] = [0, 1, 2, 3, 4, 5, 6, 7]
) -> None:
    """测量weight-8稳定子（原函数保持不变）"""
    # Reset qubits
    reset_with_noise(circuit, ancilla, gate_error_rate)
    reset_with_noise(circuit, flag1, gate_error_rate)
    reset_with_noise(circuit, flag2, gate_error_rate)
    
    # Setup for X or Z stabilizer
    if stabilizer_type == 'X':
        hadamard_with_noise(circuit, ancilla, gate_error_rate)
    else:  # Z stabilizer
        hadamard_with_noise(circuit, flag1, gate_error_rate)
        hadamard_with_noise(circuit, flag2, gate_error_rate)
    
    # Apply CNOTs with flags at specified positions, using custom ordering
    flag1_positions = set(flag_positions[:2])
    flag2_positions = set(flag_positions[2:])
    
    # Apply CNOTs according to the specified ordering
    for i in range(8):
        data_qubit_idx = cnot_ordering[i]
        cnot_with_noise(circuit, data_qubits[data_qubit_idx], ancilla, gate_error_rate)
        
        if i in flag1_positions:
            cnot_with_noise(circuit, flag1, ancilla, gate_error_rate)
        if i in flag2_positions:
            cnot_with_noise(circuit, flag2, ancilla, gate_error_rate)
    
    # Finish X or Z stabilizer
    if stabilizer_type == 'X':
        hadamard_with_noise(circuit, ancilla, gate_error_rate)
    else:  # Z stabilizer
        hadamard_with_noise(circuit, flag1, gate_error_rate)
        hadamard_with_noise(circuit, flag2, gate_error_rate)
    
    # Measure all qubits
    measure_with_noise(circuit, ancilla, measurement_error_rate)
    measure_with_noise(circuit, flag1, measurement_error_rate)
    measure_with_noise(circuit, flag2, measurement_error_rate)

def create_circuit_with_comprehensive_config(
    flag_positions: List[int], 
    cnot_ordering: List[int],
    error_rate: float = 0.001
) -> stim.Circuit:
    """创建带有自定义配置的D5电路"""
    import d5_2_flag_3_flag_exp
    
    original_func = d5_2_flag_3_flag_exp.measure_weight8_stabilizer_2flag
    
    def custom_measure(circuit, data_qubits, ancilla, flag1, flag2, 
                      gate_error_rate, measurement_error_rate, stabilizer_type):
        return measure_weight8_stabilizer_comprehensive(
            circuit, data_qubits, ancilla, flag1, flag2,
            gate_error_rate, measurement_error_rate, stabilizer_type,
            flag_positions=flag_positions,
            cnot_ordering=cnot_ordering
        )
    
    d5_2_flag_3_flag_exp.measure_weight8_stabilizer_2flag = custom_measure
    
    try:
        circuit = create_d5_circuit_level_2flag(error_rate, measurement_error=True, initial_observable=False)
    finally:
        d5_2_flag_3_flag_exp.measure_weight8_stabilizer_2flag = original_func
    
    return circuit

def test_single_configuration(config: Tuple[Tuple[int, ...], Tuple[int, ...]], timeout_seconds: int = 300) -> Tuple[str, int, float]:
    """测试单个配置，带超时保护"""
    flag_positions, cnot_ordering = config
    config_str = f"flags{list(flag_positions)}_cnot{list(cnot_ordering)}"
    
    try:
        with timeout(timeout_seconds):
            start_time = time.time()
            circuit = create_circuit_with_comprehensive_config(
                list(flag_positions), 
                list(cnot_ordering)
            )
            distance = compute_distance(circuit)
            end_time = time.time()
            
            return config_str, distance, end_time - start_time
            
    except TimeoutError:
        logging.warning(f"Timeout for configuration: {config_str}")
        return config_str, -2, timeout_seconds  # -2 indicates timeout
    except Exception as e:
        logging.error(f"Error for configuration {config_str}: {str(e)}")
        return config_str, -1, 0.0  # -1 indicates error

def save_checkpoint(checkpoint_data: dict, checkpoint_file: str):
    """保存检查点数据"""
    temp_file = checkpoint_file + ".tmp"
    with open(temp_file, 'w') as f:
        json.dump(checkpoint_data, f, indent=2)
    os.replace(temp_file, checkpoint_file)  # 原子操作，避免损坏

def load_checkpoint(checkpoint_file: str) -> Optional[dict]:
    """加载检查点数据"""
    if os.path.exists(checkpoint_file):
        try:
            with open(checkpoint_file, 'r') as f:
                return json.load(f)
        except:
            logging.error(f"Failed to load checkpoint from {checkpoint_file}")
    return None

def generate_flag_position_combinations():
    """生成所有可能的flag位置组合"""
    flag_combinations = []
    
    for positions in itertools.combinations(range(8), 4):
        for flag1_pair in itertools.combinations(positions, 2):
            flag2_pair = [p for p in positions if p not in flag1_pair]
            flag_positions = tuple(list(flag1_pair) + flag2_pair)
            flag_combinations.append(flag_positions)
    
    return flag_combinations

def generate_cnot_orderings(sample_size: Optional[int] = None):
    """生成CNOT排序"""
    if sample_size is None:
        return list(itertools.permutations(range(8)))
    else:
        import random
        all_perms = list(itertools.permutations(range(8)))
        sample_count = min(sample_size, len(all_perms))
        return random.sample(all_perms, sample_count)

def run_comprehensive_analysis_optimized(
    max_cnot_orderings: Optional[int] = 1000,
    max_workers: Optional[int] = None,
    output_file: str = "d5_comprehensive_results.json",
    checkpoint_file: str = "d5_checkpoint.json",
    chunk_size: int = 500,
    max_memory_mb: int = 8000,
    worker_timeout: int = 300,
    restart_workers_every: int = 5000  # 每处理这么多配置后重启worker进程
):
    """优化后的综合分析函数"""
    logging.info("=" * 80)
    logging.info("COMPREHENSIVE DISTANCE 5 ANALYSIS (OPTIMIZED)")
    logging.info("=" * 80)
    
    # 初始化资源监控
    monitor = ResourceMonitor()
    
    # 生成组合
    flag_combinations = generate_flag_position_combinations()
    cnot_orderings = generate_cnot_orderings(sample_size=max_cnot_orderings)
    total_configs = len(flag_combinations) * len(cnot_orderings)
    
    logging.info(f"Flag position combinations: {len(flag_combinations)}")
    logging.info(f"CNOT orderings: {len(cnot_orderings)}")
    logging.info(f"Total configurations: {total_configs:,}")
    
    # 设置worker数量
    if max_workers is None:
        # 使用较少的worker以避免资源耗尽
        max_workers = min(multiprocessing.cpu_count() - 1, 8)
    
    logging.info(f"Using {max_workers} parallel workers")
    
    # 加载检查点
    checkpoint = load_checkpoint(checkpoint_file)
    if checkpoint:
        logging.info(f"Resuming from checkpoint: {checkpoint['completed_configurations']:,} completed")
        completed_configs = set(checkpoint['completed_configs'])
        all_results = checkpoint['results']
        start_index = checkpoint['last_index']
    else:
        completed_configs = set()
        all_results = {}
        start_index = 0
    
    # 生成配置迭代器，跳过已完成的
    all_configs = [(flag_pos, cnot_ord) 
                   for flag_pos in flag_combinations 
                   for cnot_ord in cnot_orderings]
    
    remaining_configs = [config for i, config in enumerate(all_configs) 
                        if i >= start_index]
    
    logging.info(f"Remaining configurations: {len(remaining_configs):,}")
    
    # 主处理循环
    start_time = time.time()
    total_completed = len(completed_configs)
    configs_since_restart = 0
    executor = None
    
    try:
        for chunk_start in range(0, len(remaining_configs), chunk_size):
            # 检查内存使用
            if not monitor.check_resources(max_memory_mb):
                logging.warning("Memory usage too high, forcing garbage collection")
                gc.collect()
                time.sleep(5)  # 给系统一些时间恢复
                
                if not monitor.check_resources(max_memory_mb):
                    logging.error("Memory still too high, saving checkpoint and exiting")
                    break
            
            # 定期重启worker进程池
            if configs_since_restart >= restart_workers_every:
                if executor:
                    logging.info("Restarting worker pool to prevent resource exhaustion")
                    executor.shutdown(wait=True)
                    executor = None
                    gc.collect()
                    time.sleep(10)
                configs_since_restart = 0
            
            # 创建新的进程池（如果需要）
            if executor is None:
                executor = ProcessPoolExecutor(max_workers=max_workers)
            
            # 获取当前块
            chunk_end = min(chunk_start + chunk_size, len(remaining_configs))
            current_chunk = remaining_configs[chunk_start:chunk_end]
            
            logging.info(f"\nProcessing chunk {chunk_start//chunk_size + 1}...")
            
            # 提交任务
            futures = []
            for config in current_chunk:
                future = executor.submit(test_single_configuration, config, worker_timeout)
                futures.append((future, config))
            
            # 处理结果
            chunk_results = {}
            for future, config in futures:
                try:
                    config_str, distance, exec_time = future.result(timeout=worker_timeout + 10)
                    chunk_results[config_str] = {
                        'distance': distance,
                        'execution_time': exec_time
                    }
                    
                    total_completed += 1
                    configs_since_restart += 1
                    
                    # 进度报告
                    if total_completed % 100 == 0:
                        elapsed = time.time() - start_time
                        rate = total_completed / elapsed if elapsed > 0 else 0
                        eta = (total_configs - total_completed) / rate if rate > 0 else 0
                        memory_mb = monitor.get_memory_usage()
                        
                        logging.info(
                            f"Progress: {total_completed:,}/{total_configs:,} "
                            f"({100*total_completed/total_configs:.1f}%) "
                            f"Rate: {rate:.1f}/s "
                            f"ETA: {eta/60:.1f}min "
                            f"Mem: {memory_mb:.0f}MB"
                        )
                        
                except Exception as e:
                    logging.error(f"Failed to process configuration: {e}")
                    config_str = f"error_{chunk_start}_{configs_since_restart}"
                    chunk_results[config_str] = {
                        'distance': -3,  # -3 indicates processing error
                        'execution_time': 0
                    }
            
            # 更新总结果
            all_results.update(chunk_results)
            
            # 保存检查点
            checkpoint_data = {
                'completed_configurations': total_completed,
                'last_index': start_index + chunk_start + len(current_chunk),
                'completed_configs': list(completed_configs),
                'results': all_results,
                'timestamp': datetime.now().isoformat()
            }
            save_checkpoint(checkpoint_data, checkpoint_file)
            
            # 保存部分结果
            output_data = {
                'analysis_info': {
                    'total_configurations': total_configs,
                    'completed_configurations': total_completed,
                    'chunk_size': chunk_size,
                    'max_workers': max_workers,
                    'last_updated': time.time(),
                    'in_progress': True
                },
                'results': all_results
            }
            
            with open(output_file, 'w') as f:
                json.dump(output_data, f, indent=2)
            
            # 清理内存
            del chunk_results
            gc.collect()
            
    except KeyboardInterrupt:
        logging.warning("Analysis interrupted by user")
    except Exception as e:
        logging.error(f"Unexpected error: {e}")
    finally:
        # 清理资源
        if executor:
            executor.shutdown(wait=True)
        
        # 保存最终结果
        total_time = time.time() - start_time
        
        output_data = {
            'analysis_info': {
                'total_configurations': total_configs,
                'completed_configurations': total_completed,
                'total_time_seconds': total_time,
                'max_cnot_orderings': max_cnot_orderings,
                'max_workers': max_workers,
                'analysis_complete': total_completed >= total_configs,
                'timestamp': datetime.now().isoformat()
            },
            'results': all_results
        }
        
        with open(output_file, 'w') as f:
            json.dump(output_data, f, indent=2)
        
        logging.info(f"\nResults saved to {output_file}")
        logging.info(f"Total completed: {total_completed:,}/{total_configs:,}")
        logging.info(f"Total time: {total_time/3600:.1f} hours")
        
        # 分析结果
        analyze_current_results(all_results)

def analyze_current_results(results: dict):
    """分析当前结果"""
    distances = [v['distance'] for v in results.values() if v['distance'] > 0]
    
    if not distances:
        logging.info("No successful configurations found yet")
        return
    
    logging.info("\n" + "=" * 80)
    logging.info("CURRENT RESULTS ANALYSIS")
    logging.info("=" * 80)
    
    # 距离分布
    distance_counts = {}
    for d in distances:
        distance_counts[d] = distance_counts.get(d, 0) + 1
    
    logging.info("Distance distribution:")
    for dist in sorted(distance_counts.keys()):
        count = distance_counts[dist]
        percentage = 100 * count / len(distances)
        logging.info(f"  Distance {dist}: {count:,} ({percentage:.1f}%)")
    
    # 最佳配置
    best_distance = max(distances)
    best_configs = [k for k, v in results.items() if v['distance'] == best_distance]
    
    logging.info(f"\nBest distance: {best_distance}")
    logging.info(f"Configurations achieving best distance: {len(best_configs)}")
    
    # 显示前5个最佳配置
    logging.info("\nTop 5 best configurations:")
    for i, config in enumerate(best_configs[:5]):
        logging.info(f"  {i+1}. {config}")

def resume_analysis(checkpoint_file: str = "d5_checkpoint.json"):
    """从检查点恢复分析"""
    checkpoint = load_checkpoint(checkpoint_file)
    
    if not checkpoint:
        logging.error("No checkpoint file found")
        return
    
    logging.info(f"Resuming from checkpoint with {checkpoint['completed_configurations']:,} completed configurations")
    
    # 继续运行分析
    run_comprehensive_analysis_optimized(
        max_cnot_orderings=None,  # 使用所有CNOT排序
        max_workers=8,  # 减少worker数量
        output_file="d5_exhaustive_results.json",
        checkpoint_file=checkpoint_file,
        chunk_size=500,
        max_memory_mb=8000,
        worker_timeout=300,
        restart_workers_every=5000
    )

if __name__ == "__main__":
    # 选择运行模式
    import argparse
    
    parser = argparse.ArgumentParser(description='D5 Circuit Analysis')
    parser.add_argument('--resume', action='store_true', help='Resume from checkpoint')
    parser.add_argument('--workers', type=int, default=8, help='Number of parallel workers')
    parser.add_argument('--chunk-size', type=int, default=500, help='Chunk size for processing')
    parser.add_argument('--memory-limit', type=int, default=8000, help='Memory limit in MB')
    
    args = parser.parse_args()
    
    if args.resume:
        resume_analysis()
    else:
        # 全新开始
        response = input("Start exhaustive search? This will take a long time. (yes/no): ")
        if response.lower() in ['yes', 'y']:
            run_comprehensive_analysis_optimized(
                max_cnot_orderings=None,
                max_workers=args.workers,
                chunk_size=args.chunk_size,
                max_memory_mb=args.memory_limit
            )
        else:
            logging.info("Analysis cancelled")