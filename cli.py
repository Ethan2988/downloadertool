"""
命令行界面
"""
import click
import sys
from pathlib import Path
from model.models import DatabaseManager
from config.config_manager import ConfigManager
from service.download_manager import DownloadManager


@click.group()
@click.option('--config', default='config/config.json', help='配置文件路径')
@click.pass_context
def cli(ctx, config):
    """文件下载器 CLI"""
    ctx.ensure_object(dict)
    ctx.obj['config_manager'] = ConfigManager(config)
    ctx.obj['db_manager'] = DatabaseManager()
    ctx.obj['download_manager'] = DownloadManager(
        ctx.obj['db_manager'],
        ctx.obj['config_manager']
    )


@cli.command()
@click.argument('url')
@click.option('--output', '-o', help='输出文件路径')
@click.pass_context
def download(ctx, url, output):
    """下载单个文件"""
    try:
        download_manager = ctx.obj['download_manager']

        # 添加下载任务
        record_id = download_manager.add_download(url, output)

        click.echo(f"开始下载: {url}")
        click.echo(f"下载ID: {record_id}")

        # 等待下载完成
        download_manager.wait_all_complete()

        # 获取下载结果
        record = ctx.obj['db_manager'].get_record(record_id)
        if record and record.status == 'completed':
            click.echo(f"下载完成: {record.filename}")
            click.echo(f"保存路径: {record.local_path}")
        else:
            error_msg = record.error_message if record and record.error_message else "未知错误"
            click.echo(f"下载失败: {record.status if record else '未知错误'}")
            click.echo(f"失败原因: {error_msg}")

    except Exception as e:
        click.echo(f"下载失败: {e}", err=True)


@cli.command()
@click.argument('urls', nargs=-1, required=True)
@click.option('--output-dir', '-d', help='输出目录路径')
@click.pass_context
def batch_download(ctx, urls, output_dir):
    """批量下载多个文件"""
    try:
        download_manager = ctx.obj['download_manager']

        click.echo(f"开始批量下载 {len(urls)} 个文件...")

        record_ids = []
        for i, url in enumerate(urls, 1):
            try:
                # 如果指定了输出目录，则使用该目录下的默认文件名
                save_path = None
                if output_dir:
                    from pathlib import Path
                    output_dir_path = Path(output_dir)
                    output_dir_path.mkdir(parents=True, exist_ok=True)
                    # 使用默认文件名生成逻辑
                    save_path = download_manager._get_unique_filename(output_dir_path, f"download_{i}")

                record_id = download_manager.add_download(url, save_path)
                record_ids.append(record_id)
                click.echo(f"  [{i}/{len(urls)}] 添加下载任务: {url} (ID: {record_id})")

            except Exception as e:
                click.echo(f"  [{i}/{len(urls)}] 添加下载失败: {url} - {e}", err=True)

        if not record_ids:
            click.echo("没有成功添加任何下载任务")
            return

        click.echo(f"\n等待所有下载完成...")

        # 等待所有下载完成
        download_manager.wait_all_complete()

        # 统计结果
        completed_count = 0
        failed_count = 0

        click.echo("\n下载结果:")
        for record_id in record_ids:
            record = ctx.obj['db_manager'].get_record(record_id)
            if record:
                if record.status == 'completed':
                    click.echo(f"  [完成] {record.filename}")
                    completed_count += 1
                else:
                    error_msg = record.error_message if record.error_message else "未知错误"
                    click.echo(f"  [失败] {record.filename} - {error_msg}")
                    failed_count += 1

        click.echo(f"\n批量下载完成: {completed_count} 成功, {failed_count} 失败")

    except Exception as e:
        click.echo(f"批量下载失败: {e}", err=True)


@cli.command()
@click.option('--status', help='过滤状态 (pending, downloading, completed, failed, paused, cancelled)')
@click.option('--limit', default=10, help='显示记录数量')
@click.pass_context
def list(ctx, status, limit):
    """显示下载记录"""
    db_manager = ctx.obj['db_manager']
    records = db_manager.get_records(status=status, limit=limit)

    if not records:
        click.echo("没有找到下载记录")
        return

    # 显示表头
    click.echo(f"{'ID':<4} {'文件名':<30} {'状态':<12} {'大小':<10} {'进度':<8} {'创建时间':<20}")
    click.echo("-" * 90)

    for record in records:
        # 计算进度
        progress = "N/A"
        if record.file_size and record.file_size > 0:
            progress_percent = (record.downloaded_size / record.file_size) * 100
            progress = f"{progress_percent:.1f}%"

        # 格式化文件大小
        file_size = format_file_size(record.file_size) if record.file_size else "N/A"

        click.echo(f"{record.id:<4} {record.filename[:28]:<30} {record.status:<12} {file_size:<10} {progress:<8} {record.created_at.strftime('%Y-%m-%d %H:%M:%S')}")

        # 如果下载失败，显示错误信息
        if record.status == 'failed' and record.error_message:
            click.echo(f"    失败原因: {record.error_message}")


@cli.command()
@click.argument('record_id', type=int)
@click.pass_context
def status(ctx, record_id):
    """查看下载状态"""
    db_manager = ctx.obj['db_manager']
    record = db_manager.get_record(record_id)

    if not record:
        click.echo(f"未找到下载记录 ID: {record_id}")
        return

    click.echo(f"下载ID: {record.id}")
    click.echo(f"文件名: {record.filename}")
    click.echo(f"状态: {record.status}")
    click.echo(f"文件大小: {format_file_size(record.file_size)}")
    click.echo(f"已下载: {format_file_size(record.downloaded_size)}")

    # 计算进度
    if record.file_size and record.file_size > 0:
        progress_percent = (record.downloaded_size / record.file_size) * 100
        click.echo(f"进度: {progress_percent:.1f}%")
    else:
        click.echo("进度: N/A")

    # 如果下载失败，显示错误信息
    if record.status == 'failed' and record.error_message:
        click.echo(f"失败原因: {record.error_message}")


@cli.command()
@click.argument('record_id', type=int)
@click.pass_context
def pause(ctx, record_id):
    """暂停下载"""
    download_manager = ctx.obj['download_manager']
    download_manager.pause_download(record_id)
    click.echo(f"已暂停下载 ID: {record_id}")


@cli.command()
@click.argument('record_id', type=int)
@click.pass_context
def resume(ctx, record_id):
    """恢复下载"""
    download_manager = ctx.obj['download_manager']
    download_manager.resume_download(record_id)
    click.echo(f"已恢复下载 ID: {record_id}")


@cli.command()
@click.argument('record_id', type=int)
@click.pass_context
def cancel(ctx, record_id):
    """取消下载"""
    download_manager = ctx.obj['download_manager']
    download_manager.cancel_download(record_id)
    click.echo(f"已取消下载 ID: {record_id}")


@cli.command()
@click.pass_context
def active(ctx):
    """显示活跃下载"""
    download_manager = ctx.obj['download_manager']
    active_downloads = download_manager.get_active_downloads()

    if not active_downloads:
        click.echo("当前没有活跃的下载")
        return

    click.echo("活跃下载:")
    for record_id in active_downloads:
        progress = download_manager.get_download_progress(record_id)
        if progress:
            click.echo(f"  ID: {record_id}, 文件名: {progress['filename']}, 进度: {progress['progress'] * 100:.1f}%")


@cli.command()
@click.pass_context
def config(ctx):
    """显示当前配置"""
    config_manager = ctx.obj['config_manager']

    click.echo("当前配置:")
    click.echo(f"  下载目录: {config_manager.download_dir}")
    click.echo(f"  最大并发数: {config_manager.max_concurrent_downloads}")
    click.echo(f"  超时时间: {config_manager.timeout}秒")
    click.echo(f"  重试次数: {config_manager.retry_count}")
    click.echo(f"  重试延迟: {config_manager.retry_delay}秒")
    click.echo(f"  分块大小: {config_manager.chunk_size}字节")
    click.echo(f"  启用进度条: {config_manager.enable_progress_bar}")


def format_file_size(size_bytes):
    """格式化文件大小"""
    if size_bytes is None:
        return "N/A"

    for unit in ['B', 'KB', 'MB', 'GB']:
        if size_bytes < 1024.0:
            return f"{size_bytes:.1f} {unit}"
        size_bytes /= 1024.0
    return f"{size_bytes:.1f} TB"


if __name__ == '__main__':
    cli()