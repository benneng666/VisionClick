for mod_name in ['core.action_executor', 'core.automation', 'core.executor', 'core.hotkey_listener', 'core.ocr_engine', 'core.recorder', 'core.step_data', 'ui.main_window', 'ui.action_edit_dialog', 'ui.log_browser', 'ui.point_picker', 'ui.region_selector', 'ui.step_list_widget']:
    try:
        mod = __import__(mod_name, fromlist=['*'])
        names = [n for n in dir(mod) if not n.startswith('_')]
        print(f'{mod_name}: {names[:15]}')
    except Exception as e:
        print(f'{mod_name}: ERROR - {e}')
