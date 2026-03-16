"""
AIOps Platform - Remediation Engine
=====================================
Executes remediation actions decided by the Decision Engine.
Triggers Ansible playbooks or direct kubectl commands for self-healing.

Part of: Intelligent IT Infrastructure Operations Platform
"""

import os
import logging
import subprocess
import json
from datetime import datetime
from typing import Dict, List, Any, Optional

logger = logging.getLogger('aiops.remediation_engine')

ANSIBLE_PLAYBOOK_DIR = os.getenv('ANSIBLE_PLAYBOOK_DIR', '/app/automation/ansible')
NAMESPACE = os.getenv('K8S_NAMESPACE', 'aiops')


class RemediationEngine:
    """
    Executes automated remediation actions for infrastructure self-healing.
    Supports Ansible playbook execution and direct kubectl commands.
    """

    PLAYBOOK_MAP = {
        'restart_pod': 'restart_pod.yml',
        'scale_deployment': 'scale_deployment.yml',
        'redeploy_service': 'redeploy_service.yml'
    }

    def __init__(self, playbook_dir: str = ANSIBLE_PLAYBOOK_DIR, namespace: str = NAMESPACE):
        self.playbook_dir = playbook_dir
        self.namespace = namespace
        self.action_log: List[Dict] = []
        self.max_actions_per_hour = 10
        logger.info(f"RemediationEngine initialized - playbooks: {self.playbook_dir}")

    def execute_remediation(self, decision: Dict[str, Any]) -> Dict[str, Any]:
        """
        Execute remediation actions from a decision report.
        
        Args:
            decision: Decision dict from DecisionEngine.make_decision()
        Returns:
            Execution report with results for each action.
        """
        report = {
            'timestamp': datetime.utcnow().isoformat(),
            'actions_requested': len(decision.get('recommended_actions', [])),
            'actions_executed': 0,
            'actions_skipped': 0,
            'results': []
        }

        if not decision.get('requires_immediate_action', False):
            report['status'] = 'no_action_needed'
            return report

        # Rate limiting
        recent = [a for a in self.action_log
                  if (datetime.utcnow() - datetime.fromisoformat(a['timestamp'])).total_seconds() < 3600]
        if len(recent) >= self.max_actions_per_hour:
            report['status'] = 'rate_limited'
            logger.warning(f"Rate limited: {len(recent)} actions in last hour")
            return report

        for action in decision.get('recommended_actions', []):
            action_type = action.get('action', '')
            result = self._execute_action(action_type, action)
            report['results'].append(result)
            if result['success']:
                report['actions_executed'] += 1
            else:
                report['actions_skipped'] += 1

        report['status'] = 'completed'
        return report

    def _execute_action(self, action_type: str, action_details: Dict) -> Dict[str, Any]:
        """Execute a single remediation action."""
        result = {
            'action': action_type,
            'timestamp': datetime.utcnow().isoformat(),
            'success': False,
            'method': 'unknown',
            'output': ''
        }

        playbook = self.PLAYBOOK_MAP.get(action_type)
        if playbook:
            playbook_path = os.path.join(self.playbook_dir, playbook)
            if os.path.exists(playbook_path):
                result = self._run_ansible_playbook(playbook_path, action_type, action_details)
            else:
                result = self._run_kubectl_command(action_type, action_details)
        else:
            result['output'] = f'Unknown action type: {action_type}'
            logger.error(result['output'])

        self.action_log.append(result)
        return result

    def _run_ansible_playbook(self, playbook_path: str, action_type: str, details: Dict) -> Dict[str, Any]:
        """Execute an Ansible playbook."""
        result = {'action': action_type, 'timestamp': datetime.utcnow().isoformat(),
                  'method': 'ansible', 'success': False, 'output': ''}
        
        extra_vars = {'target_namespace': self.namespace}
        if action_type == 'restart_pod':
            extra_vars['target_pod'] = details.get('target', 'webapp')
        elif action_type == 'scale_deployment':
            extra_vars['target_deployment'] = details.get('target', 'webapp')
            extra_vars['target_replicas'] = details.get('replicas', 5)
        elif action_type == 'redeploy_service':
            extra_vars['target_deployment'] = details.get('target', 'webapp')

        cmd = ['ansible-playbook', playbook_path, '-e', json.dumps(extra_vars)]
        
        try:
            proc = subprocess.run(cmd, capture_output=True, text=True, timeout=300)
            result['success'] = proc.returncode == 0
            result['output'] = proc.stdout if proc.returncode == 0 else proc.stderr
            logger.info(f"Ansible playbook {action_type}: {'SUCCESS' if result['success'] else 'FAILED'}")
        except subprocess.TimeoutExpired:
            result['output'] = 'Playbook execution timed out'
            logger.error(result['output'])
        except Exception as e:
            result['output'] = str(e)
            logger.error(f"Ansible execution error: {e}")
        
        return result

    def _run_kubectl_command(self, action_type: str, details: Dict) -> Dict[str, Any]:
        """Fallback: execute kubectl commands directly."""
        result = {'action': action_type, 'timestamp': datetime.utcnow().isoformat(),
                  'method': 'kubectl', 'success': False, 'output': ''}

        target = details.get('target', 'webapp')
        
        cmd_map = {
            'restart_pod': f'kubectl delete pod -l app={target} -n {self.namespace} --grace-period=30',
            'scale_deployment': f'kubectl scale deployment {target} --replicas={details.get("replicas", 5)} -n {self.namespace}',
            'redeploy_service': f'kubectl rollout restart deployment {target} -n {self.namespace}'
        }

        cmd = cmd_map.get(action_type)
        if not cmd:
            result['output'] = f'No kubectl mapping for {action_type}'
            return result

        try:
            proc = subprocess.run(cmd.split(), capture_output=True, text=True, timeout=120)
            result['success'] = proc.returncode == 0
            result['output'] = proc.stdout if proc.returncode == 0 else proc.stderr
            logger.info(f"kubectl {action_type}: {'SUCCESS' if result['success'] else 'FAILED'}")
        except Exception as e:
            result['output'] = str(e)
            logger.error(f"kubectl error: {e}")

        return result

    def restart_pod(self, pod_name: str = 'webapp') -> Dict:
        """Convenience: restart a specific pod."""
        return self._execute_action('restart_pod', {'target': pod_name})

    def scale_deployment(self, deployment: str = 'webapp', replicas: int = 5) -> Dict:
        """Convenience: scale a deployment."""
        return self._execute_action('scale_deployment', {'target': deployment, 'replicas': replicas})

    def redeploy_service(self, deployment: str = 'webapp') -> Dict:
        """Convenience: perform rolling restart."""
        return self._execute_action('redeploy_service', {'target': deployment})

    def get_action_history(self, limit: int = 20) -> List[Dict]:
        """Get recent remediation action history."""
        return self.action_log[-limit:]

    def get_remediation_stats(self) -> Dict[str, Any]:
        """Get remediation statistics."""
        total = len(self.action_log)
        success = sum(1 for a in self.action_log if a.get('success'))
        return {
            'total_actions': total,
            'successful': success,
            'failed': total - success,
            'success_rate': round(success / max(total, 1) * 100, 1),
            'actions_by_type': {t: sum(1 for a in self.action_log if a.get('action') == t)
                                for t in set(a.get('action', '') for a in self.action_log)}
        }


if __name__ == '__main__':
    engine = RemediationEngine()
    print("=== Remediation Engine Test ===")
    print(f"Playbook dir: {engine.playbook_dir}")
    print(f"Available actions: {list(engine.PLAYBOOK_MAP.keys())}")
    stats = engine.get_remediation_stats()
    print(f"Stats: {stats}")
